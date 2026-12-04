import { SupabaseConfigurationError, SupabaseResponseError, SupabaseRpcError, SupabaseRpcClient, SupabaseTimeoutError } from './supabase.js';
import { applicationResponse } from './provider-applications.js';
import { documentAccess } from './provider-document-access.js';
import type { AdminAlert, AdminCatalogItem, AdminNormalizationDetail, AdminNormalizationGroup, AdminNormalizationQueueRow, AdminQualityIssue, AdminUser, Env, OcrCorrection, PackageCandidate, PackageItem, PackageLocation, PackageOffer, PackageResolutionResponse, PackageSolution, RateLimitBinding, ResolutionCandidate, ResolutionResponse, RpcClient, SearchRow, ServiceSummaryRow } from './types.js';
import { specimenSearchGuidance } from './search_guidance.js';
import { catalogSearchSuggestions, hepaticSearchNotice, verifyCatalogSearchSuggestions } from './catalog_search_suggestions.js';
import {
  buildPackageResolution,
  normalizeBatchRpcPayload,
  parseBatchRequest,
  readCatalogSegments,
  type ParsedBatchRequest,
} from './batch.js';
import {
  OcrInputError,
  OcrRecognitionError,
  OcrUnavailableError,
  parseOcrImageInput,
  recognizeOrderImage,
  recognizeOrderImageViaService,
} from './ocr.js';

interface Dependencies {
  rpc: RpcClient;
  authenticateAdmin?: (request: Request, env: Env) => Promise<AdminUser | null>;
  authenticateUser?: (request: Request, env: Env) => Promise<AuthenticatedUser | null>;
}

// Search terms, OCR text and provider responses must not be retained by an
// intermediary/browser cache as a side channel for health-related queries.
const JSON_HEADERS = {
  'content-type': 'application/json; charset=utf-8',
  'cache-control': 'no-store',
  'x-content-type-options': 'nosniff',
  'referrer-policy': 'no-referrer',
  'content-security-policy': "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
  'x-frame-options': 'DENY',
  'permissions-policy': 'camera=(), microphone=(), geolocation=(), payment=(), usb=()',
  'strict-transport-security': 'max-age=63072000; includeSubDomains; preload',
};
const ANALYTICS_EVENTS = new Set([
  'consent_granted',
  'search_completed',
  'package_resolved',
  'package_resolved_from_image',
  'provider_contact_clicked',
  'pwa_installed',
]);
const ANALYTICS_METADATA_KEYS = new Set(['result_count', 'item_count', 'status', 'review_required', 'surface']);
const ANALYTICS_STATUSES = new Set(['ready', 'partial', 'needs_clarification', 'no_match']);
const ANALYTICS_SURFACES = new Set(['web', 'pwa', 'android', 'ios']);
const OFFER_CLICK_TYPES = new Set(['booking', 'study', 'location', 'provider']);
const FEEDBACK_CHOICES = new Set(['yes', 'partly', 'no']);
const FEEDBACK_HELPFUL_CHOICES = new Set([...FEEDBACK_CHOICES, 'not_applicable']);
const FEEDBACK_REASONS = new Set([
  'repeated_information',
  'missing_price',
  'wrong_branch',
  'unrelated_result',
  'unclear_information',
  'other',
]);
const FEEDBACK_RESULT_STATES = new Set(['results', 'no_match', 'ambiguous', 'manual']);
const FEEDBACK_CHANNELS = new Set(['public', 'closed_android']);
const AUTH_USER_MAX_RESPONSE_BYTES = 64 * 1024;
const MAX_PUBLIC_PAYLOAD_DEPTH = 32;
const MAX_PUBLIC_PAYLOAD_ENTRIES = 1_000;
const MAX_PUBLIC_PAYLOAD_STRING_LENGTH = 64 * 1024;
const SENSITIVE_PUBLIC_PAYLOAD_KEY = /(password|passphrase|secret|token|authorization|cookie|api[_-]?key|private[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret)/i;
const MAX_CORS_ORIGIN_LIST_LENGTH = 4_096;
const MAX_CORS_ORIGINS = 32;

export function createHandler(dependencies: Dependencies) {
  return async function handle(request: Request, env: Env): Promise<Response> {
    const corsInput = env.ALLOWED_ORIGINS ?? env.ALLOWED_ORIGIN;
    const corsOrigins = configuredCorsOrigins(corsInput);
    const requestOrigin = request.headers.get('origin');
    const origin = corsOriginForRequest(corsOrigins, requestOrigin);
    const requestId = requestIdFor(request);
    // Only explicitly named local/test environments may relax origin and
    // abuse-control requirements. An omitted or unknown APP_ENV must never
    // silently downgrade a deployment into development behavior.
    const relaxedEnvironment = env.APP_ENV === 'development' || env.APP_ENV === 'test';
    if (!relaxedEnvironment && !isSecureConfiguredOrigins(corsInput)) {
      console.error(JSON.stringify({ event: 'api_configuration_error', request_id: requestId, reason: 'https_origin_required' }));
      return errorJson('service_not_configured', 'The API is not securely configured.', 503, origin, requestId, 'API.SERVER.CONFIGURATION', 'high', false);
    }
    // When the plural setting is supplied, enforce the allowlist at the HTTP
    // boundary. A non-browser client can still spoof Origin, so this is not
    // authentication; it only prevents accidental cross-origin exposure.
    const allowlistMode = env.ALLOWED_ORIGINS !== undefined;
    if (allowlistMode && requestOrigin && !origin) {
      return errorJson('cors_origin_not_allowed', 'The request origin is not allowed.', 403, '', requestId, 'API.SERVER.CORS_ORIGIN', 'medium', false);
    }
    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: corsHeaders(origin) });
    }
    try {
      const url = new URL(request.url);
      if (url.pathname === '/health' && request.method === 'GET') {
        return json({ status: 'ok', service: 'pruevia-api', version: env.API_VERSION ?? 'v1' }, 200, origin);
      }
      const rateLimitResponse = await enforceRateLimit(request, url, env, origin, requestId);
      if (rateLimitResponse) return rateLimitResponse;
      if (url.pathname === '/api/v1/provider-intake' && request.method === 'GET') {
        return json(await dependencies.rpc.call('api_provider_intake_info', {}, { admin: true }), 200, origin);
      }
      if (url.pathname === '/api/v1/search' && request.method === 'GET') {
        return await searchResponse(request, url, dependencies.rpc, env, origin, requestId);
      }
      if (url.pathname === '/api/v1/resolve' && request.method === 'POST') {
        return await resolveResponse(request, dependencies.rpc, env, origin, requestId);
      }
      if (url.pathname === '/api/v1/resolve-batch' && request.method === 'POST') {
        return await resolveBatchResponse(request, dependencies.rpc, env, origin);
      }
      if (url.pathname === '/api/v1/resolve-image' && request.method === 'POST') {
        return await resolveImageResponse(request, dependencies.rpc, env, origin, requestId);
      }
      if (url.pathname === '/api/v1/events' && request.method === 'POST') {
        if (env.PUBLIC_ANALYTICS_ENABLED !== 'true') return json({ error: { code: 'analytics_disabled', message: 'La medición de uso no está disponible.' } }, 503, origin);
        return await analyticsEventResponse(request, dependencies.rpc, origin);
      }
      if (url.pathname === '/api/v1/events/offer-click' && request.method === 'POST') {
        if (env.PUBLIC_ANALYTICS_ENABLED !== 'true') return json({ error: { code: 'analytics_disabled', message: 'La medición de uso no está disponible.' } }, 503, origin);
        return await offerClickResponse(request, dependencies.rpc, origin);
      }
      if (url.pathname === '/api/v1/android-pilot' && request.method === 'GET') {
        return json(await dependencies.rpc.call('api_android_pilot_info', {}), 200, origin);
      }
      if (url.pathname === '/api/v1/feedback' && request.method === 'POST') {
        return await productFeedbackResponse(request, dependencies.rpc, origin);
      }
      if (url.pathname === '/api/v1/tester-interest' && request.method === 'POST') {
        return await testerInterestResponse(request, dependencies.rpc, origin);
      }
      if (url.pathname === '/api/v1/services' && request.method === 'GET') {
        return json({ error: { code: 'route_requires_id', message: 'Use /api/v1/services/{id}' } }, 400, origin);
      }
      const serviceMatch = url.pathname.match(/^\/api\/v1\/services\/([^/]+)(?:\/(providers))?$/i);
      if (serviceMatch && request.method === 'GET') {
        if (!isUuid(serviceMatch[1])) return json({ error: { code: 'invalid_id', message: 'service id must be a UUID' } }, 400, origin);
        const payload = await dependencies.rpc.call('api_service_detail', { p_service_id: serviceMatch[1] });
        if (!payload) return json(null, 404, origin);
        const publicPayload = sanitizePublicPayload(payload);
        return json(serviceMatch[2] ? { service_id: serviceMatch[1], providers: (publicPayload as { offers?: unknown[] }).offers ?? [] } : publicPayload, 200, origin);
      }
      const providerMatch = url.pathname.match(/^\/api\/v1\/providers\/([^/]+)(?:\/(services))?$/i);
      if (providerMatch && request.method === 'GET') {
        if (!isUuid(providerMatch[1])) return json({ error: { code: 'invalid_id', message: 'provider id must be a UUID' } }, 400, origin);
        const payload = await dependencies.rpc.call('api_provider_detail', { p_provider_brand_id: providerMatch[1] });
        if (!payload) return json(null, 404, origin);
        const publicPayload = sanitizePublicPayload(payload);
        return json(providerMatch[2] ? { provider_id: providerMatch[1], services: (publicPayload as { services?: unknown[] }).services ?? [] } : publicPayload, 200, origin);
      }
      if (url.pathname.startsWith('/api/v1/admin/')) {
        return await adminResponse(request, url, env, dependencies.rpc, origin, requestId, dependencies.authenticateAdmin ?? verifyAdmin);
      }
      if (url.pathname.startsWith('/api/v1/provider/')) {
        return await providerResponse(request, url, env, dependencies.rpc, origin, dependencies.authenticateUser ?? verifyUser);
      }
      return json({ error: { code: 'not_found', message: 'Route not found' } }, 404, origin);
    } catch (error) {
      const failure = classifyFailure(error, new URL(request.url).pathname);
      // Do not log query text, request bodies, tokens or upstream response
      // bodies.  The stable tag/request id is enough to correlate the event
      // with an operator trace without retaining clinical data.
      console.error(JSON.stringify({
        event: 'api_error',
        request_id: requestId,
        method: request.method,
        path: new URL(request.url).pathname,
        operation: failure.operation,
        error_tag: failure.errorTag,
        code: failure.code,
        severity: failure.severity,
        retryable: failure.retryable,
        status: failure.status,
        detail: safeErrorDetail(error),
      }));
      return json({
        error: {
          code: failure.code,
          type: failure.type,
          error_tag: failure.errorTag,
          severity: failure.severity,
          retryable: failure.retryable,
          operation: failure.operation,
          message: failure.message,
          request_id: requestId,
        },
      }, failure.status, origin, requestId);
    }
  };
}

export function createWorkerHandler(env: Env) {
  return createHandler({ rpc: new SupabaseRpcClient(env) });
}

export interface ScheduledNormalizationResult {
  enabled: boolean;
  skipped?: 'disabled' | 'invalid_actor';
  request_id?: string;
  result?: Record<string, unknown>;
}

/**
 * Runs only the database's exact/approved-alias matcher. The feature is
 * deliberately opt-in: installing a cron trigger must not mutate the catalog
 * until an operator configures an explicit actor and enables it.
 */
export async function runScheduledNormalizationReprocess(
  env: Env,
  rpc: RpcClient = new SupabaseRpcClient(env),
  scheduledTime = Date.now(),
): Promise<ScheduledNormalizationResult> {
  if (env.NORMALIZATION_REPROCESS_ENABLED !== 'true') {
    return { enabled: false, skipped: 'disabled' };
  }
  const reviewerId = env.NORMALIZATION_REPROCESS_ADMIN_USER_ID?.trim() ?? '';
  if (!isUuid(reviewerId)) {
    console.error(JSON.stringify({ event: 'normalization_cron_skipped', reason: 'invalid_actor' }));
    return { enabled: false, skipped: 'invalid_actor' };
  }
  const limit = parsePositiveInt(env.NORMALIZATION_REPROCESS_LIMIT, 200, 1, 200);
  const requestId = `normalization-cron-${new Date(scheduledTime).toISOString()}`;
  // The scheduled path has its own database RPC. The older Admin RPC also
  // considers search/OCR inputs and must never be used by an unattended job.
  const result = await rpc.call<Record<string, unknown>>('api_admin_reprocess_exact_crawler_normalizations', {
    p_reviewer_user_id: reviewerId,
    p_limit: limit,
    p_apply: true,
    p_request_id: requestId,
  }, { admin: true });
  return { enabled: true, request_id: requestId, result };
}

async function searchResponse(request: Request, url: URL, rpc: RpcClient, env: Env, origin: string, requestId: string): Promise<Response> {
  const query = (url.searchParams.get('q') ?? '').trim();
  if (!query || query.length > 200 || !/[\p{L}\p{N}]/u.test(query)) {
    return json({ error: { code: 'invalid_query', message: 'q is required and must be at most 200 characters' } }, 400, origin);
  }
  const limit = parseBoundedInt(url.searchParams.get('limit'), 20, 1, 100);
  const latitude = parseCoordinate(url.searchParams.get('lat'), -90, 90);
  const longitude = parseCoordinate(url.searchParams.get('lng'), -180, 180);
  if ((latitude === null) !== (longitude === null) || Number.isNaN(latitude) || Number.isNaN(longitude)) {
    return json({ error: { code: 'invalid_coordinates', message: 'lat and lng must be provided together' } }, 400, origin);
  }
  const domain = url.searchParams.get('domain') ?? 'health_diagnostics';
  if (!/^[a-z][a-z0-9_]{1,63}$/.test(domain)) {
    return json({ error: { code: 'invalid_domain', message: 'domain is invalid' } }, 400, origin);
  }
  const notice = domain === 'health_diagnostics' ? hepaticSearchNotice(query) : undefined;
  // Older clients label every suggestion as a spelling correction and cannot
  // display the explanation that individual components do not define a panel.
  const canShowSuggestions = domain === 'health_diagnostics'
    && (!notice || url.searchParams.get('notice_supported') === '1');
  const locationId = url.searchParams.get('location_id');
  if (locationId && !isUuid(locationId)) {
    return json({ error: { code: 'invalid_location_id', message: 'location_id must be a UUID' } }, 400, origin);
  }
  const selectedIdInput = url.searchParams.get('selected_service_id');
  if (selectedIdInput !== null && !isUuid(selectedIdInput)) {
    return json({ error: { code: 'invalid_selected_service_id', message: 'El estudio elegido no es válido. Vuelve a seleccionarlo.' } }, 400, origin);
  }
  const selectedId = selectedIdInput?.toLowerCase() ?? null;
  if (domain === 'health_diagnostics') {
    const guidance = await specimenSearchGuidance(query, rpc);
    if (guidance) {
      if (selectedId) return json({ error: { code: 'selection_not_available', message: 'La búsqueda cambió. Elige una opción de los resultados actuales.' } }, 409, origin);
      return json({ query, results: [], suggestions: [], guidance }, 200, origin);
    }
  }
  const rows = await rpc.call<SearchRow[]>('api_search', {
    p_query: query,
    p_domain_code: domain,
    p_latitude: latitude,
    p_longitude: longitude,
    p_location_id: locationId,
    p_limit: limit,
  });
  const grouped = groupSearchRows(rows ?? []);
  const resolution = await rpc.call<ResolutionResponse>('api_resolve_search', {
    p_query: query,
    p_domain_code: domain,
    p_latitude: latitude,
    p_longitude: longitude,
    p_location_id: locationId,
    p_limit: limit,
  });
  await captureResolutionReview(resolution, rpc, domain, requestId, request, env);
  const publicResolution = isResolutionResponse(resolution) ? sanitizePublicResolution(resolution) : null;
  if (selectedId) {
    // A visitor may explicitly choose a displayed study. This is a request-local
    // choice, never a learned alias or an automatic clinical equivalence. Check
    // membership again against the current public candidates before retrieving
    // the chosen study's normal branch/price-aware search rows.
    const candidates = groupResolutionCandidates(publicResolution?.candidates ?? []);
    let candidate: Record<string, unknown> | undefined = candidates.find((entry) => entry.service.id === selectedId)?.service;
    if (!candidate && (!publicResolution || publicResolution.status === 'resolved')) {
      candidate = grouped.find((entry) => entry.service.id === selectedId)?.service;
    }
    if (!candidate && candidates.length === 0 && canShowSuggestions) {
      const suggestions = await searchSpellingSuggestions(rpc, query, requestId, env);
      const suggestion = suggestions.find((entry) => entry.item_id === selectedId);
      if (suggestion) candidate = {
        id: suggestion.item_id,
        display_name: suggestion.display_name,
        matched_term: suggestion.display_name,
        term_source: 'suggestion',
        confidence: 0,
        resolution_status: 'ambiguous',
      };
    }
    const selectedName = candidate ? safePublicText(candidate.display_name, 200) : null;
    if (!candidate || !selectedName) {
      return json({ error: { code: 'selection_not_available', message: 'Esta opción ya no aparece en la búsqueda. Revisa los resultados y vuelve a elegir.' } }, 409, origin);
    }
    if (domain === 'health_diagnostics' && env.RADIOGRAPHY_PROTOCOL_GUARD_ENABLED === 'true') {
      const selection = await rpc.call<unknown>('api_validate_radiography_selection', {
        p_query: query,
        p_service_id: selectedId,
      });
      if (!isRecord(selection) || selection.selection_allowed !== true) {
        return json({ error: { code: 'selection_requires_clarification', message: 'Esta opción no confirma todos los detalles de tu búsqueda. Revisa la orden o precisa el estudio.' } }, 409, origin);
      }
    }
    const chosenRows = await rpc.call<SearchRow[]>('api_search', {
      p_query: selectedName,
      p_domain_code: domain,
      p_latitude: latitude,
      p_longitude: longitude,
      p_location_id: locationId,
      p_limit: limit,
    });
    const chosen = groupSearchRows(chosenRows ?? [])
      .find((entry) => entry.service.id === selectedId);
    const results = await addServiceSummaries([{
      service: {
        ...candidate,
        id: selectedId,
        display_name: selectedName,
        resolution_status: 'resolved',
        selection_method: 'user_confirmed',
      },
      // Use the existing effective-price and concrete-location RPC contract;
      // no offers from a different candidate can enter a confirmed selection.
      offers: chosen?.offers ?? [],
    }], rpc, requestId);
    return json({ query, results, suggestions: [], ...(notice ? { notice } : {}) }, 200, origin);
  }
  if (publicResolution && publicResolution.status !== 'resolved') {
    const results = await addServiceSummaries(groupResolutionCandidates(publicResolution.candidates ?? []), rpc, requestId);
    return json({ query, results, suggestions: results.length || !canShowSuggestions ? [] : await searchSpellingSuggestions(rpc, query, requestId, env),
      ...(results.length ? {} : { notice }) }, 200, origin);
  }
  if (grouped.length > 0) {
    const results = await addServiceSummaries(grouped, rpc, requestId);
    return json({ query, results }, 200, origin);
  }

  // Keep the public search useful when the clinical catalog recognizes a
  // service but no provider has a current offer. The search UI can then say
  // "recognized, no active offer" instead of looking like a typo/no-match.
  const results = await addServiceSummaries(groupResolutionCandidates(publicResolution?.candidates ?? []), rpc, requestId);
  return json({ query, results, suggestions: results.length || !canShowSuggestions ? [] : await searchSpellingSuggestions(rpc, query, requestId, env),
    ...(results.length ? {} : { notice }) }, 200, origin);
}

async function searchSpellingSuggestions(rpc: RpcClient, query: string, requestId: string, env: Env): Promise<Array<{ item_id: string; display_name: string }>> {
  try {
    const candidates = await catalogSearchSuggestions(query, rpc, env.SUPABASE_URL);
    if (candidates.length || hepaticSearchNotice(query)) return candidates;
  } catch {
    console.error(JSON.stringify({ event: 'catalog_search_suggestions_failed', request_id: requestId }));
    if (hepaticSearchNotice(query)) return [];
  }
  try {
    const rows = await rpc.call<unknown[]>('api_search_spelling_suggestions', {
      p_query: query,
      p_limit: 5,
    }, { admin: true });
    const suggestions = (Array.isArray(rows) ? rows : [])
      .filter(isRecord)
      .slice(0, 5)
      .flatMap((row) => {
        const name = safePublicText(row.display_name, 200);
        return isUuidValue(row.item_id) && name
          ? [{ item_id: row.item_id, display_name: name }]
          : [];
      });
    return verifyCatalogSearchSuggestions(suggestions.map(row => [row.item_id, row.display_name]), rpc, query);
  } catch (error) {
    // Staggered DB deployments must not break public search.
    console.error(JSON.stringify({
      event: 'search_spelling_suggestions_failed',
      request_id: requestId,
      error_tag: error instanceof SupabaseRpcError ? error.tag : 'SEARCH_SUGGESTIONS',
    }));
    return [];
  }
}

async function addServiceSummaries<T extends { service: Record<string, unknown> }>(
  groups: T[],
  rpc: RpcClient,
  requestId: string,
): Promise<T[]> {
  const serviceIds = [...new Set(groups
    .map((group) => stringValue(group.service.id))
    .filter((id): id is string => id !== null && isUuidValue(id)))]
    .slice(0, 100);
  if (serviceIds.length === 0) return groups;
  try {
    const rows = await rpc.call<ServiceSummaryRow[]>('api_service_summaries', {
      p_service_ids: serviceIds,
      p_locale: 'es-MX',
    }, { admin: true });
    const summaries = new Map<string, { description: string; sourceUrl: string | null }>();
    for (const value of Array.isArray(rows) ? rows.slice(0, 100) : []) {
      if (!isRecord(value) || !isUuidValue(value.service_id)) continue;
      const description = safePublicText(value.description, 700);
      if (!description) continue;
      summaries.set(value.service_id, {
        description,
        sourceUrl: safeHttpUrl(value.source_url),
      });
    }
    return groups.map((group) => {
      const id = stringValue(group.service.id);
      const summary = id ? summaries.get(id) : undefined;
      return {
        ...group,
        service: {
          ...group.service,
          description: summary?.description ?? null,
          description_source_url: summary?.sourceUrl ?? null,
        },
      };
    });
  } catch (error) {
    // Descriptions aid comprehension but an optional lookup must never take
    // down patient search during a staggered API/database deployment.
    console.error(JSON.stringify({
      event: 'service_summary_lookup_failed',
      request_id: requestId,
      error_tag: error instanceof SupabaseRpcError ? error.tag : 'SERVICE_SUMMARY',
    }));
    return groups;
  }
}

async function resolveResponse(request: Request, rpc: RpcClient, env: Env, origin: string, requestId: string): Promise<Response> {
  const input = await readJsonObject(request, 16_384, origin);
  if (input instanceof Response) return input;
  const query = typeof input.text === 'string' ? input.text.trim() : '';
  if (!query || query.length > 200 || !/[\p{L}\p{N}]/u.test(query)) {
    return json({ error: { code: 'invalid_query', message: 'text is required and must be at most 200 characters' } }, 400, origin);
  }
  const domain = typeof input.domain === 'string' && input.domain !== '' ? input.domain : 'health_diagnostics';
  if (!/^[a-z][a-z0-9_]{1,63}$/.test(domain)) {
    return json({ error: { code: 'invalid_domain', message: 'domain is invalid' } }, 400, origin);
  }
  const limit = typeof input.limit === 'number' && Number.isInteger(input.limit)
    ? Math.max(1, Math.min(input.limit, 50))
    : 20;
  const latitude = parseInputCoordinate(input.latitude, -90, 90);
  const longitude = parseInputCoordinate(input.longitude, -180, 180);
  if ((latitude === null) !== (longitude === null) || Number.isNaN(latitude) || Number.isNaN(longitude)) {
    return json({ error: { code: 'invalid_coordinates', message: 'latitude and longitude must be provided together' } }, 400, origin);
  }
  const locationId = input.location_id === undefined || input.location_id === null ? null : input.location_id;
  if (locationId !== null && (typeof locationId !== 'string' || !isUuid(locationId))) {
    return json({ error: { code: 'invalid_location_id', message: 'location_id must be a UUID' } }, 400, origin);
  }
  const payload = await rpc.call<ResolutionResponse>('api_resolve_search', {
    p_query: query,
    p_domain_code: domain,
    p_latitude: latitude,
    p_longitude: longitude,
    p_location_id: locationId,
    p_limit: limit,
  });
  await captureResolutionReview(payload, rpc, domain, requestId, request, env);
  return json(sanitizePublicResolution(payload), 200, origin);
}

/**
 * Review capture is deliberately best effort for the public request. A queue
 * outage must not turn a valid patient-facing resolution into a 5xx, while
 * the capture RPC itself remains service-role-only and deduplicated in SQL.
 */
async function captureResolutionReview(payload: ResolutionResponse, rpc: RpcClient, domain: string, requestId: string, request: Request, env: Env): Promise<void> {
  if (env.PUBLIC_SEARCH_REVIEW_CAPTURE_ENABLED !== 'true') return;
  if (payload?.status !== 'ambiguous' && payload?.status !== 'no_match') return;
  if (!await allowReviewCapture(request, env)) return;
  try {
    await rpc.call('api_record_resolution_review', {
      p_payload: payload,
      p_input_type: 'search',
      p_scope_key: domain,
    }, { admin: true });
    } catch (error) {
      console.error(JSON.stringify({
        event: 'resolution_review_capture_failed',
        request_id: requestId,
        error_tag: error instanceof SupabaseRpcError ? error.tag : 'REVIEW_CAPTURE',
      retryable: error instanceof SupabaseRpcError ? error.retryable : true,
    }));
  }
}

async function allowReviewCapture(request: Request, env: Env): Promise<boolean> {
  const limiter = env.REVIEW_CAPTURE_RATE_LIMITER;
  if (!limiter) {
    return env.APP_ENV === 'development' || env.APP_ENV === 'test';
  }
  try {
    const clientResult = await limiter.limit({ key: `review_capture:${rateLimitIdentity(request)}` });
    if (!clientResult.success) return false;
    // The per-client key stops one caller from flooding the queue. A second
    // shared key also bounds a distributed botnet using the same binding.
    const globalResult = await limiter.limit({ key: 'review_capture:global' });
    return globalResult.success;
  } catch {
    return env.APP_ENV === 'development' || env.APP_ENV === 'test';
  }
}

function isResolutionResponse(value: unknown): value is ResolutionResponse {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return false;
  const candidate = value as { status?: unknown; candidates?: unknown };
  return (candidate.status === 'resolved' || candidate.status === 'ambiguous' || candidate.status === 'no_match')
    && Array.isArray(candidate.candidates);
}

function sanitizePublicResolution(payload: ResolutionResponse): ResolutionResponse {
  const status = payload?.status === 'resolved' || payload?.status === 'ambiguous' || payload?.status === 'no_match'
    ? payload.status
    : 'no_match';
  const candidates = isResolutionResponse(payload)
    ? payload.candidates
      // The RPC boundary is untrusted at runtime. Do not let one malformed
      // candidate turn a patient request into a Worker exception.
      .filter((candidate): candidate is ResolutionCandidate => isRecord(candidate) && isUuidValue(candidate.service_id))
      .slice(0, 20)
      .map((candidate) => {
        const offers = Array.isArray(candidate.offers) ? candidate.offers.filter(isRecord) : [];
        return {
          service_id: candidate.service_id,
          display_name: safePublicText(candidate.display_name, 500),
          matched_term: safePublicText(candidate.matched_term, 500),
          term_source: safePublicText(candidate.term_source, 100),
          provider_brand_id: stringValue(candidate.provider_brand_id),
          confidence: Math.max(0, Math.min(1, numberValue(candidate.confidence) ?? 0)),
          resolution_status: candidate.resolution_status === 'resolved' ? 'resolved' as const : 'ambiguous' as const,
          match_method: safePublicText(candidate.match_method, 100),
          // Explanations can contain resolver evidence and internal metadata.
          // They are available only through the authenticated Admin detail API.
          explanation: {},
          offers: status === 'resolved' ? offers.slice(0, 100).map(sanitizePublicOffer) : [],
        };
      })
    : [];
  return {
    query: safePublicText(payload?.query, 200),
    normalized_query: safePublicText(payload?.normalized_query, 200),
    engine_version: safePublicText(payload?.engine_version, 100),
    status,
    candidates,
  };
}

function sanitizePublicOffer(offer: Record<string, unknown>): Record<string, unknown> {
  const source = sanitizeOfferSource(offer);
  return {
    offer_id: stringValue(offer.offer_id),
    provider_brand_id: stringValue(offer.provider_brand_id),
    provider_name: safePublicText(offer.provider_name, 300),
    provider_location_id: stringValue(offer.provider_location_id),
    provider_location_name: safePublicText(offer.provider_location_name, 300),
    latitude: numberValue(offer.latitude),
    longitude: numberValue(offer.longitude),
    distance_meters: numberValue(offer.distance_meters),
    source_url: safeHttpUrl(offer.source_url),
    ...(source ? {
      study_url: source.study_url ?? null,
      location_url: source.location_url ?? null,
      booking_url: source.booking_url ?? null,
      link_capability: source.link_capability ?? null,
    } : {}),
    price_type: safePublicText(offer.price_type, 100),
    price_key: safePublicText(offer.price_key, 100),
    amount_minor: numberValue(offer.amount_minor),
    currency: safePublicText(offer.currency, 3),
    price_last_seen_at: safePublicText(offer.price_last_seen_at, 80),
  };
}

/**
 * Links come from crawled/provider data and are untrusted. Keep each URL
 * independently sanitized and expose only the capability declared by the
 * source. A provider page must never be presented as a study+branch deep link.
 */
function sanitizeOfferSource(value: object): {
  url: string | null;
  study_url?: string;
  location_url?: string;
  booking_url?: string;
  link_capability?: string;
  last_seen_at: string | null;
} | null {
  const row = value as Record<string, unknown>;
  const url = safeHttpUrl(row.source_url);
  const studyUrl = safeHttpUrl(row.study_url);
  const locationUrl = safeHttpUrl(row.location_url);
  const bookingUrl = safeHttpUrl(row.booking_url);
  // A booking form is not an informational study page. Keep its separate
  // backend field without promoting it to a study deep link.
  const bookingUsedAsStudy = studyUrl !== null && studyUrl === bookingUrl;
  const informationalStudyUrl = bookingUsedAsStudy ? null : studyUrl;
  let capability = stringValue(row.link_capability);
  if (bookingUsedAsStudy) {
    capability = locationUrl ? 'location_only' : url ? 'provider_only' : 'none';
  } else if (capability === 'study_and_location'
    && (!informationalStudyUrl || informationalStudyUrl !== locationUrl)) {
    // Two independent URLs do not prove one page has both selections fixed.
    capability = informationalStudyUrl ? 'study_only'
      : locationUrl ? 'location_only' : url ? 'provider_only' : 'none';
  }
  const lastSeenAt = stringValue(row.price_last_seen_at);
  if (!url && !studyUrl && !locationUrl && !bookingUrl) return null;
  const source: {
    url: string | null;
    study_url?: string;
    location_url?: string;
    booking_url?: string;
    link_capability?: string;
    last_seen_at: string | null;
  } = { url, last_seen_at: lastSeenAt };
  if (informationalStudyUrl) source.study_url = informationalStudyUrl;
  if (locationUrl) source.location_url = locationUrl;
  if (bookingUrl) source.booking_url = bookingUrl;
  if (capability && ['study_only', 'location_only', 'study_and_location', 'provider_only', 'none'].includes(capability)) {
    source.link_capability = capability;
  }
  return source;
}

function safePublicText(value: unknown, maxLength: number): string {
  return (stringValue(value) ?? '').slice(0, maxLength);
}

function sanitizePackageResolution(payload: PackageResolutionResponse): PackageResolutionResponse {
  const items = Array.isArray(payload.items)
    ? payload.items.filter(isRecord).slice(0, 30).map(sanitizePackageItem)
    : [];
  return {
    query: safePublicText(payload.query, 4_000),
    engine_version: safePublicText(payload.engine_version, 100),
    objective: isPackageObjective(payload.objective) ? payload.objective : 'all_in_one',
    package_status: isPackageStatus(payload.package_status) ? payload.package_status : 'no_match',
    coverage_status: isCoverageStatus(payload.coverage_status) ? payload.coverage_status : 'none',
    items,
    ...(Array.isArray(payload.ocr_corrections)
      ? { ocr_corrections: payload.ocr_corrections.slice(0, 30).map(sanitizePackageOcrCorrection).filter((correction): correction is NonNullable<PackageResolutionResponse['ocr_corrections']>[number] => correction !== null) }
      : {}),
    clarifications: Array.isArray(payload.clarifications)
      ? payload.clarifications.filter(isRecord).slice(0, 30).map((clarification) => ({
        index: safePackageIndex(clarification.index),
        input: safePublicText(clarification.input, 200),
        reason_code: safePublicText(clarification.reason_code, 100),
        candidates: Array.isArray(clarification.candidates)
          ? clarification.candidates.filter(isRecord).slice(0, 20).map(sanitizePackageCandidate).filter((candidate): candidate is PackageCandidate => candidate !== null)
          : [],
      }))
      : [],
    solutions: Array.isArray(payload.solutions) ? payload.solutions.filter(isRecord).slice(0, 20).map(sanitizePackageSolution) : [],
  };
}

function sanitizePackageItem(item: PackageItem): PackageItem {
  const correction = sanitizeOcrCorrection(item.ocr_correction);
  const preparationNote = typeof item.preparation_note === 'string'
    && item.preparation_note.trim().length > 0
    && item.preparation_note.length <= 100
    ? item.preparation_note.trim()
    : null;
  return {
    index: safePackageIndex(item.index),
    input: safePublicText(item.input, 200),
    normalized_query: safePublicText(item.normalized_query, 200),
    status: isPackageItemStatus(item.status) ? item.status : 'no_match',
    candidates: Array.isArray(item.candidates)
      ? item.candidates.filter(isRecord).slice(0, 20).map(sanitizePackageCandidate).filter((candidate): candidate is PackageCandidate => candidate !== null)
      : [],
    ...(item.reason_code ? { reason_code: safePublicText(item.reason_code, 100) } : {}),
    ...(preparationNote ? { preparation_note: safePublicText(preparationNote, 100) } : {}),
    ...(correction ? { ocr_correction: correction } : {}),
  };
}

function sanitizePackageCandidate(candidate: PackageCandidate): PackageCandidate | null {
  if (!isRecord(candidate) || !isUuidValue(candidate.service_id)) return null;
  return {
    service_id: candidate.service_id,
    display_name: safePublicText(candidate.display_name, 500),
    matched_term: safePublicText(candidate.matched_term, 500),
    term_source: safePublicText(candidate.term_source, 100),
    confidence: clampUnit(numberValue(candidate.confidence) ?? 0),
    resolution_status: candidate.resolution_status === 'resolved' ? 'resolved' : 'ambiguous',
    match_method: safePublicText(candidate.match_method, 100),
    // Resolver explanations can contain internal evidence and raw ingest data.
    // They are for the authenticated Admin detail endpoint only.
    explanation: {},
  };
}

function sanitizeOcrCorrection(value: unknown): OcrCorrection | null {
  if (!isRecord(value)) return null;
  const correctionType = value.correction_type;
  if (correctionType !== 'character_confusion' && correctionType !== 'spacing' && correctionType !== 'lexical_review') return null;
  return {
    suggested_text: safePublicText(value.suggested_text, 200),
    correction_type: correctionType,
    confidence: clampUnit(numberValue(value.confidence) ?? 0),
    source_note: safePublicText(value.source_note, 200) || null,
  };
}

function sanitizePackageOcrCorrection(value: unknown): NonNullable<PackageResolutionResponse['ocr_corrections']>[number] | null {
  if (!isRecord(value)) return null;
  const correction = sanitizeOcrCorrection(value);
  if (!correction) return null;
  return {
    index: safePackageIndex(value.index),
    input: safePublicText(value.input, 200),
    ...correction,
  };
}

function sanitizePackageSolution(solution: PackageSolution): PackageSolution {
  return {
    coverage_count: nonNegativeInteger(solution.coverage_count),
    requested_count: nonNegativeInteger(solution.requested_count),
    coverage_percent: Math.max(0, Math.min(100, numberValue(solution.coverage_percent) ?? 0)),
    missing_item_indexes: Array.isArray(solution.missing_item_indexes)
      ? solution.missing_item_indexes.slice(0, 30).map(safePackageIndex)
      : [],
    location_count: nonNegativeInteger(solution.location_count),
    locations: Array.isArray(solution.locations)
      ? solution.locations.filter(isRecord).slice(0, 20).map(sanitizePackageLocation).filter((location): location is PackageLocation => location !== null)
      : [],
    total_amount_minor: numberValue(solution.total_amount_minor),
    currency: safePublicText(solution.currency, 3) || null,
    requires_quote: solution.requires_quote === true,
    distance_meters: numberValue(solution.distance_meters),
    selected_offers: Array.isArray(solution.selected_offers)
      ? solution.selected_offers.slice(0, 30).filter(isRecord).map(sanitizePackageOffer)
      : [],
  };
}

function sanitizePackageLocation(location: PackageLocation): PackageLocation | null {
  if (!isRecord(location)) return null;
  const id = stringValue(location.id);
  if (!id) return null;
  return {
    id: id.slice(0, 100),
    name: safePublicText(location.name, 300),
    provider_brand_id: stringValue(location.provider_brand_id)?.slice(0, 100) ?? '',
    provider_name: safePublicText(location.provider_name, 300),
    latitude: numberValue(location.latitude),
    longitude: numberValue(location.longitude),
    distance_meters: numberValue(location.distance_meters),
  };
}

function sanitizePackageOffer(offer: Record<string, unknown>): Record<string, unknown> {
  const source = sanitizeOfferSource(offer);
  return {
    item_index: safePackageIndex(offer.item_index),
    item_id: stringValue(offer.item_id)?.slice(0, 100) ?? '',
    offer_id: stringValue(offer.offer_id)?.slice(0, 100) ?? '',
    provider_brand_id: stringValue(offer.provider_brand_id)?.slice(0, 100) ?? '',
    provider_name: safePublicText(offer.provider_name, 300),
    provider_location_id: stringValue(offer.provider_location_id)?.slice(0, 100) ?? '',
    provider_location_name: safePublicText(offer.provider_location_name, 300),
    amount_minor: numberValue(offer.amount_minor),
    currency: safePublicText(offer.currency, 3) || null,
    requires_quote: offer.requires_quote === true,
    source_url: safeHttpUrl(offer.source_url),
    ...(source ? {
      study_url: source.study_url ?? null,
      location_url: source.location_url ?? null,
      booking_url: source.booking_url ?? null,
      link_capability: source.link_capability ?? null,
    } : {}),
  };
}

function clampUnit(value: number): number { return Math.max(0, Math.min(1, value)); }

function nonNegativeInteger(value: unknown): number {
  const number = numberValue(value);
  return number !== null && Number.isInteger(number) && number >= 0 ? number : 0;
}

function safePackageIndex(value: unknown): number {
  const number = nonNegativeInteger(value);
  return number <= 30 ? number : 0;
}

function isPackageObjective(value: unknown): value is PackageResolutionResponse['objective'] {
  return value === 'all_in_one' || value === 'lowest_cost' || value === 'nearest' || value === 'balanced';
}

function isPackageStatus(value: unknown): value is PackageResolutionResponse['package_status'] {
  return value === 'ready' || value === 'needs_clarification' || value === 'partial' || value === 'no_match';
}

function isCoverageStatus(value: unknown): value is PackageResolutionResponse['coverage_status'] {
  return value === 'complete' || value === 'partial' || value === 'none';
}

function isPackageItemStatus(value: unknown): value is PackageItem['status'] {
  return value === 'resolved' || value === 'ambiguous' || value === 'no_match';
}

function sanitizePublicPayload(value: unknown, depth = 0): unknown {
  if (typeof value === 'string') {
    // A bounded RPC response can still contain one pathological string. Keep
    // the admin/public copy bounded before recursively rebuilding it.
    return value.length > MAX_PUBLIC_PAYLOAD_STRING_LENGTH
      ? value.slice(0, MAX_PUBLIC_PAYLOAD_STRING_LENGTH)
      : value;
  }
  if (!value || typeof value !== 'object') return value;
  // Raw ingest evidence is untrusted and may contain arbitrarily nested JSON.
  // Stop before recursion can exhaust the Worker stack while retaining all
  // ordinary public/admin response shapes.
  if (depth >= MAX_PUBLIC_PAYLOAD_DEPTH) return null;
  // A bounded response body can still contain a huge number of tiny array
  // elements/keys. Reject oversized collections before allocating a second
  // recursively sanitized copy, preventing cardinality-based CPU/memory DoS.
  if (Array.isArray(value)) {
    if (value.length > MAX_PUBLIC_PAYLOAD_ENTRIES) return null;
    return value.map((entry) => sanitizePublicPayload(entry, depth + 1));
  }
  if (!isRecord(value)) return value;
  const entries = Object.entries(value);
  if (entries.length > MAX_PUBLIC_PAYLOAD_ENTRIES) return null;
  return Object.fromEntries(entries.map(([key, entry]) => [
    key,
    SENSITIVE_PUBLIC_PAYLOAD_KEY.test(key)
      ? '[REDACTED]'
      : isUrlField(key) ? safeHttpUrl(entry) : sanitizePublicPayload(entry, depth + 1),
  ]));
}

function isUrlField(key: string): boolean {
  const normalized = key.toLowerCase();
  return normalized === 'url'
    || normalized === 'uri'
    || normalized === 'href'
    || normalized.endsWith('_url')
    || normalized.endsWith('_uri');
}

async function resolveBatchResponse(request: Request, rpc: RpcClient, env: Env, origin: string): Promise<Response> {
  const input = await readJsonObject(request, 16_384, origin);
  if (input instanceof Response) return input;
  const parsed = parseBatchRequest(input);
  if (!parsed.ok) return json({ error: parsed.error }, 400, origin);
  const context = parsePackageContext(input, origin);
  if (context instanceof Response) return context;
  return json(await resolvePackagePayload(parsed.value, context, rpc, false, env.RADIOGRAPHY_PROTOCOL_GUARD_ENABLED === 'true'), 200, origin);
}

async function resolveImageResponse(request: Request, rpc: RpcClient, env: Env, origin: string, requestId?: string): Promise<Response> {
  const contentLength = Number(request.headers.get('content-length') ?? 0);
  if (Number.isFinite(contentLength) && contentLength > 8_000_000) {
    return json({ error: { code: 'payload_too_large', message: 'The image request is too large' } }, 413, origin);
  }
  let body: unknown;
  try {
    body = JSON.parse(await readRequestText(request, 8_000_000));
  } catch (error) {
    if (error instanceof RequestBodyTooLargeError) {
      return json({ error: { code: 'payload_too_large', message: 'The image request is too large' } }, 413, origin);
    }
    if (error instanceof RequestBodyTimeoutError) {
      return json({ error: { code: 'request_timeout', message: 'Request body timed out' } }, 408, origin);
    }
    if (error instanceof RequestBodyEncodingError) {
      return json({ error: { code: 'unsupported_content_encoding', message: 'Compressed request bodies are not supported' } }, 415, origin);
    }
    return json({ error: { code: 'invalid_json', message: 'Request body must be valid JSON' } }, 400, origin);
  }
  if (!body || typeof body !== 'object' || Array.isArray(body)) {
    return json({ error: { code: 'invalid_body', message: 'Request body must be an object' } }, 400, origin);
  }
  const input = body as Record<string, unknown>;
  const context = parsePackageContext(input, origin);
  if (context instanceof Response) return context;
  let image;
  try {
    image = parseOcrImageInput(input);
  } catch (error) {
    if (error instanceof OcrInputError) return json({ error: { code: error.code, message: error.message } }, 400, origin);
    throw error;
  }
  let ocr;
  try {
    ocr = env.OCR_SERVICE_URL
      ? await recognizeOrderImageViaService(
        env.OCR_SERVICE_URL,
        env.OCR_SERVICE_TOKEN,
        image,
        parsePositiveInt(env.OCR_SERVICE_TIMEOUT_MS, 20_000, 1_000, 60_000),
        env.APP_ENV === 'development' || env.APP_ENV === 'test',
      )
      : await recognizeOrderImage(env.AI, image, env.OCR_AI_MODEL);
  } catch (error) {
    if (error instanceof OcrUnavailableError) {
      return errorJson(
        error.code,
        'La lectura de recetas no está disponible en este momento.',
        503,
        origin,
        requestId,
        'API.OCR.UNAVAILABLE',
        'medium',
        true,
      );
    }
    if (error instanceof OcrRecognitionError) {
      return errorJson(
        error.code,
        'No pudimos leer la receta con suficiente seguridad. Revisa el texto e inténtalo de nuevo.',
        502,
        origin,
        requestId,
        'API.OCR.RECOGNITION',
        'medium',
        true,
      );
    }
    throw error;
  }
  const parsed = parseBatchRequest({
    text: ocr.text,
    objective: input.objective,
    max_solutions: input.max_solutions,
  });
  if (!parsed.ok) {
    return json({
      error: { code: 'ocr_unusable', message: 'OCR text could not be converted into study entries' },
      ocr: { engine: ocr.engine, model: ocr.model, text: ocr.text },
    }, 422, origin);
  }
  const packageResult = await resolvePackagePayload(parsed.value, context, rpc, true, env.RADIOGRAPHY_PROTOCOL_GUARD_ENABLED === 'true');
  const lowConfidenceLines = (ocr.lines ?? [])
    .filter((line) => line.confidence !== null && line.confidence < 0.9)
    .map((line) => line.text);
  return json({
    ocr: {
      engine: ocr.engine,
      model: ocr.model,
      input_bytes: ocr.input_bytes,
      text: ocr.text,
      confidence: ocr.confidence ?? null,
      lines: ocr.lines ?? null,
      review_required: lowConfidenceLines.length > 0,
      low_confidence_lines: lowConfidenceLines,
    },
    ...packageResult,
  }, 200, origin);
}

async function analyticsEventResponse(request: Request, rpc: RpcClient, origin: string): Promise<Response> {
  const body = await readJsonObject(request, 4_096, origin);
  if (body instanceof Response) return body;
  if (typeof body.event_name !== 'string' || !ANALYTICS_EVENTS.has(body.event_name)) {
    return json({ error: { code: 'invalid_event', message: 'event_name is not supported' } }, 400, origin);
  }
  if (typeof body.anonymous_id !== 'string' || !isUuid(body.anonymous_id)) {
    return json({ error: { code: 'invalid_anonymous_id', message: 'anonymous_id must be a UUID' } }, 400, origin);
  }
  const metadata = parseAnalyticsMetadata(body.metadata);
  if (metadata === null) {
    return json({ error: { code: 'invalid_metadata', message: 'metadata contains unsupported or oversized values' } }, 400, origin);
  }
  return json(await rpc.call('api_record_analytics_event', {
    p_event_name: body.event_name,
    p_anonymous_id: body.anonymous_id,
    p_metadata: metadata,
  }), 202, origin);
}

async function offerClickResponse(request: Request, rpc: RpcClient, origin: string): Promise<Response> {
  const body = await readJsonObject(request, 4_096, origin);
  if (body instanceof Response) return body;
  if (
    typeof body.anonymous_id !== 'string' || !isUuid(body.anonymous_id)
    || typeof body.offer_id !== 'string' || !isUuid(body.offer_id)
    || typeof body.service_id !== 'string' || !isUuid(body.service_id)
    || typeof body.provider_brand_id !== 'string' || !isUuid(body.provider_brand_id)
    || (body.provider_location_id !== null && body.provider_location_id !== undefined
      && (typeof body.provider_location_id !== 'string' || !isUuid(body.provider_location_id)))
    || typeof body.link_type !== 'string' || !OFFER_CLICK_TYPES.has(body.link_type)
    || typeof body.surface !== 'string' || !ANALYTICS_SURFACES.has(body.surface)
  ) {
    return json({ error: { code: 'invalid_offer_click', message: 'offer click is invalid' } }, 400, origin);
  }
  const result = await rpc.call<Record<string, unknown>>('api_record_offer_click', {
    p_anonymous_id: body.anonymous_id,
    p_offer_id: body.offer_id,
    p_catalog_item_id: body.service_id,
    p_provider_brand_id: body.provider_brand_id,
    p_provider_location_id: body.provider_location_id ?? null,
    p_link_type: body.link_type,
    p_surface: body.surface,
  });
  if (typeof result.error === 'string') {
    return json({ error: { code: 'invalid_offer_click', message: 'offer click is invalid' } }, 400, origin);
  }
  return json({ accepted: true }, 202, origin);
}

async function productFeedbackResponse(request: Request, rpc: RpcClient, origin: string): Promise<Response> {
  const body = await readJsonObject(request, 4_096, origin);
  if (body instanceof Response) return body;
  const reasons = Array.isArray(body.reasons) ? body.reasons : [];
  const comment = typeof body.comment === 'string' ? body.comment.trim() : null;
  const appVersion = typeof body.app_version === 'string' ? body.app_version.trim() : null;
  if (
    typeof body.experience !== 'string' || !FEEDBACK_CHOICES.has(body.experience)
    || typeof body.helpful !== 'string' || !FEEDBACK_HELPFUL_CHOICES.has(body.helpful)
    || typeof body.expected !== 'string' || !FEEDBACK_CHOICES.has(body.expected)
    || reasons.length > 6 || reasons.some((reason) => typeof reason !== 'string' || !FEEDBACK_REASONS.has(reason))
    || typeof body.surface !== 'string' || !ANALYTICS_SURFACES.has(body.surface)
    || typeof body.channel !== 'string' || !FEEDBACK_CHANNELS.has(body.channel)
    || typeof body.result_state !== 'string' || !FEEDBACK_RESULT_STATES.has(body.result_state)
    || typeof body.result_count !== 'number' || !Number.isInteger(body.result_count)
    || body.result_count < 0 || body.result_count > 1_000
    || (appVersion !== null && appVersion.length > 40)
    || (comment !== null && (comment.length < 1 || comment.length > 500))
    || (comment !== null && (body.channel !== 'closed_android' || body.adult_confirmed !== true))
  ) {
    return json({ error: { code: 'invalid_feedback', message: 'feedback is invalid' } }, 400, origin);
  }
  // No query, service/provider identifier or free-form context is accepted.
  // The explicit allowlist below is the complete persistence contract.
  const result = await rpc.call<Record<string, unknown>>('api_submit_product_feedback', {
    p_experience: body.experience,
    p_helpful: body.helpful,
    p_expected: body.expected,
    p_reasons: reasons,
    p_surface: body.surface,
    p_channel: body.channel,
    p_result_state: body.result_state,
    p_result_count: body.result_count,
    p_app_version: appVersion || null,
    p_comment: comment || null,
    p_adult_confirmed: body.adult_confirmed === true,
  });
  if (result.error === 'feedback_disabled') {
    return json({ error: { code: 'feedback_disabled', message: 'feedback is not currently available' } }, 503, origin);
  }
  if (typeof result.error === 'string') {
    return json({ error: { code: 'invalid_feedback', message: 'feedback is invalid' } }, 400, origin);
  }
  return json({ accepted: true }, 202, origin);
}

async function testerInterestResponse(request: Request, rpc: RpcClient, origin: string): Promise<Response> {
  const body = await readJsonObject(request, 4_096, origin);
  if (body instanceof Response) return body;
  // A hidden honeypot absorbs simple form bots without retaining their input.
  if (body.website !== undefined && body.website !== '') {
    return json({ accepted: true }, 202, origin);
  }
  const email = typeof body.play_email === 'string' ? body.play_email.trim().toLowerCase() : '';
  const name = typeof body.name === 'string' ? body.name.trim() : '';
  const androidVersion = typeof body.android_version === 'string' ? body.android_version.trim() : null;
  const noticeVersion = typeof body.notice_version === 'string' ? body.notice_version.trim() : '';
  if (
    email.length > 254 || !/^[^\s@]+@gmail\.com$/.test(email)
    || name.length < 2 || name.length > 120 || /[\u0000-\u001f\u007f]/.test(name)
    || (body.android_version !== undefined && body.android_version !== null && typeof body.android_version !== 'string')
    || (androidVersion !== null && (androidVersion.length > 80 || /[\u0000-\u001f\u007f]/.test(androidVersion)))
    || body.age_confirmed !== true || body.notice_accepted !== true
    || noticeVersion.length < 3 || noticeVersion.length > 80
  ) {
    return json({ error: { code: 'invalid_tester_interest', message: 'tester interest is invalid' } }, 400, origin);
  }
  const result = await rpc.call<Record<string, unknown>>('api_submit_tester_interest_v3', {
    p_email: email,
    p_name: name,
    p_age_confirmed: true,
    p_notice_version: noticeVersion,
    p_android_version: androidVersion || null,
  });
  if (result.error === 'tester_intake_disabled') {
    return json({ error: { code: 'tester_intake_disabled', message: 'tester intake is not currently available' } }, 503, origin);
  }
  if (result.error === 'tester_intake_full') {
    return json({ error: { code: 'tester_intake_full', message: 'tester cohort is complete' } }, 409, origin);
  }
  if (typeof result.error === 'string') {
    return json({ error: { code: 'invalid_tester_interest', message: 'tester interest is invalid' } }, 400, origin);
  }
  // New and duplicate emails intentionally receive the same response.
  return json({ accepted: true }, 202, origin);
}

function parseAnalyticsMetadata(value: unknown): Record<string, unknown> | null {
  if (value === undefined) return {};
  if (!isRecord(value)) return null;
  const metadata: Record<string, unknown> = {};
  for (const [key, entry] of Object.entries(value)) {
    if (!ANALYTICS_METADATA_KEYS.has(key)) return null;
    if (key === 'result_count' || key === 'item_count') {
      if (typeof entry !== 'number' || !Number.isInteger(entry) || entry < 0 || entry > 1000) return null;
      metadata[key] = entry;
    } else if (key === 'review_required') {
      if (typeof entry !== 'boolean') return null;
      metadata[key] = entry;
    } else if (key === 'status') {
      if (typeof entry !== 'string' || !ANALYTICS_STATUSES.has(entry)) return null;
      metadata[key] = entry;
    } else if (key === 'surface') {
      if (typeof entry !== 'string' || !ANALYTICS_SURFACES.has(entry)) return null;
      metadata[key] = entry;
    }
  }
  return metadata;
}

class RequestBodyTooLargeError extends Error {}
class RequestBodyTimeoutError extends Error {}
class RequestBodyEncodingError extends Error {}
const REQUEST_BODY_MAX_SECONDS = 30;
// A bounded byte count alone is not enough: a chunked request can contain
// millions of tiny chunks and exhaust object overhead before reaching that
// byte limit. Cloudflare normally delivers much larger chunks; this cap is a
// defensive ceiling for hostile clients and malformed upstream streams.
const REQUEST_BODY_MAX_CHUNKS = 4_096;

async function readRequestText(request: Request, maxBytes: number): Promise<string> {
  const encoding = request.headers.get('content-encoding')?.trim().toLowerCase() ?? '';
  // The Worker intentionally accepts identity-encoded JSON only. Automatic
  // decompression would make the byte ceiling ambiguous and can turn a tiny
  // compressed request into a CPU/memory amplification vector.
  if (encoding !== '' && encoding !== 'identity') throw new RequestBodyEncodingError();
  // Reject malformed or duplicated Content-Length values. A proxy that sees
  // a different length from the Worker could otherwise parse the same body
  // under conflicting boundaries (the stream cap below remains the final
  // defense for chunked requests without this header).
  const declaredLength = request.headers.get('content-length')?.trim();
  if (declaredLength !== undefined && declaredLength !== null && declaredLength !== ''
      && (!/^\d{1,10}$/.test(declaredLength) || Number(declaredLength) > maxBytes)) {
    throw new RequestBodyTooLargeError();
  }
  if (!request.body) return '';
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let totalBytes = 0;
  let chunkCount = 0;
  const deadline = Date.now() + REQUEST_BODY_MAX_SECONDS * 1000;
  try {
    while (true) {
      const { done, value } = await readRequestChunk(reader, deadline);
      if (done) break;
      chunkCount += 1;
      if (chunkCount > REQUEST_BODY_MAX_CHUNKS) {
        throw new RequestBodyTooLargeError();
      }
      totalBytes += value.byteLength;
      if (totalBytes > maxBytes) {
        throw new RequestBodyTooLargeError();
      }
      chunks.push(value);
    }
  } catch (error) {
    try { await reader.cancel(); } catch { /* best-effort cleanup */ }
    throw error;
  } finally {
    reader.releaseLock();
  }
  const bodyBytes = new Uint8Array(totalBytes);
  let offset = 0;
  for (const chunk of chunks) {
    bodyBytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return new TextDecoder().decode(bodyBytes);
}

async function readRequestChunk(
  reader: ReadableStreamDefaultReader<Uint8Array>,
  deadline: number,
): Promise<ReadableStreamReadResult<Uint8Array>> {
  const remainingMs = deadline - Date.now();
  if (remainingMs <= 0) throw new RequestBodyTimeoutError();
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new RequestBodyTimeoutError()), remainingMs);
    reader.read().then(
      (result) => { clearTimeout(timer); resolve(result); },
      (error) => { clearTimeout(timer); reject(error); },
    );
  });
}

async function readBoundedResponseText(response: Response, maxBytes: number): Promise<string> {
  const encoding = response.headers.get('content-encoding')?.trim().toLowerCase() ?? '';
  const encoded = encoding !== '' && encoding !== 'identity';
  if (encoded && !['gzip', 'br', 'deflate'].includes(encoding)) throw new Error('unsupported auth response encoding');
  const length = response.headers.get('content-length')?.trim() ?? null;
  // Workers exposes a decoded response stream while an upstream compressed
  // Content-Length may still describe the encoded bytes. The stream limit is
  // the authoritative bound for encoded responses.
  if (length !== null && (!/^\d{1,8}$/.test(length) || (!encoded && Number(length) > maxBytes))) {
    throw new Error('auth response exceeds limit');
  }
  const reader = response.body?.getReader();
  if (!reader) {
    if (length !== null && Number(length) !== 0) throw new Error('auth response length mismatch');
    return '';
  }
  const bytes = new Uint8Array(maxBytes);
  let offset = 0;
  try {
    while (true) {
      const chunk = await reader.read();
      if (chunk.done) break;
      if (offset + chunk.value.byteLength > maxBytes) throw new Error('auth response exceeds limit');
      bytes.set(chunk.value, offset);
      offset += chunk.value.byteLength;
    }
  } catch (error) {
    try { await reader.cancel(); } catch { /* best-effort cleanup */ }
    throw error;
  } finally {
    reader.releaseLock();
  }
  if (!encoded && length !== null && offset !== Number(length)) throw new Error('auth response length mismatch');
  return new TextDecoder().decode(bytes.subarray(0, offset));
}

interface PackageContext {
  domain: string;
  latitude: number | null;
  longitude: number | null;
  location_id: string | null;
}

function parsePackageContext(input: Record<string, unknown>, origin: string): PackageContext | Response {
  const domain = typeof input.domain === 'string' && input.domain !== '' ? input.domain : 'health_diagnostics';
  if (!/^[a-z][a-z0-9_]{1,63}$/.test(domain)) {
    return json({ error: { code: 'invalid_domain', message: 'domain is invalid' } }, 400, origin);
  }
  const latitude = parseInputCoordinate(input.latitude, -90, 90);
  const longitude = parseInputCoordinate(input.longitude, -180, 180);
  if ((latitude === null) !== (longitude === null) || Number.isNaN(latitude) || Number.isNaN(longitude)) {
    return json({ error: { code: 'invalid_coordinates', message: 'latitude and longitude must be provided together' } }, 400, origin);
  }
  const locationId = input.location_id === undefined || input.location_id === null ? null : input.location_id;
  if (locationId !== null && (typeof locationId !== 'string' || !isUuid(locationId))) {
    return json({ error: { code: 'invalid_location_id', message: 'location_id must be a UUID' } }, 400, origin);
  }
  return { domain, latitude, longitude, location_id: locationId as string | null };
}

async function resolvePackagePayload(
  parsed: ParsedBatchRequest,
  context: PackageContext,
  rpc: RpcClient,
  fromOcr = false,
  guardRadiography = false,
): Promise<PackageResolutionResponse> {
  guardRadiography = guardRadiography && context.domain === 'health_diagnostics';
  const effective = await segmentFreeFormPackageText(parsed, context.domain, rpc);
  const raw = await rpc.call<unknown>(guardRadiography ? 'api_resolve_radiography_package' : fromOcr ? 'api_resolve_ocr_package' : 'api_resolve_package', {
    p_items: effective.items,
    ...(guardRadiography ? { p_original_items: effective.original_items ?? [], p_from_ocr: fromOcr } : {}),
    p_domain_code: context.domain,
    p_latitude: context.latitude,
    p_longitude: context.longitude,
    p_location_id: context.location_id,
    p_limit: 10,
  });
  return sanitizePackageResolution(buildPackageResolution(
    normalizeBatchRpcPayload(raw),
    effective.original_text,
    effective.objective,
    effective.max_solutions,
    effective.preparation_notes,
  ));
}

/**
 * A prescription may arrive as one OCR/text line without punctuation. Ask the
 * database for a catalog-backed segmentation only for that narrow case. The
 * RPC is deliberately advisory: malformed, ambiguous, or unavailable results
 * leave the original single item untouched and therefore cannot fabricate a
 * package. Explicit `items` requests and already-separated text never incur
 * this extra lookup.
 */
async function segmentFreeFormPackageText(
  parsed: ParsedBatchRequest,
  domain: string,
  rpc: RpcClient,
): Promise<ParsedBatchRequest> {
  if (
    parsed.input_source !== 'text'
    || parsed.items.length !== 1
    || parsed.preparation_notes.length > 0
    || !/\s/.test(parsed.original_text)
    || /[\n;,]/.test(parsed.original_text)
  ) {
    return parsed;
  }

  let response: unknown;
  try {
    response = await rpc.call<unknown>('api_segment_package_text', {
      p_text: parsed.original_text,
      p_domain_code: domain,
      p_max_items: 30,
    });
  } catch {
    // The segmentation migration can be rolled out independently. Falling
    // back to the regular resolver keeps existing clients functional while it
    // is unavailable; a database outage in the actual package RPC is still
    // surfaced normally below.
    console.warn(JSON.stringify({
      event: 'api_degraded',
      error_tag: 'API.PACKAGE.SEGMENTATION_FALLBACK',
      operation: 'package_search',
      reason: 'segmenter_unavailable',
    }));
    return parsed;
  }
  const segments = readCatalogSegments(response, parsed.original_text);
  return segments === null ? parsed : { ...parsed, items: segments, original_items: [...segments] };
}

async function adminResponse(request: Request, url: URL, env: Env, rpc: RpcClient, origin: string, requestId: string, authenticateAdmin: (request: Request, env: Env) => Promise<AdminUser | null>): Promise<Response> {
  const user = await authenticateAdmin(request, env);
  if (!user) {
    return json({ error: { code: 'unauthorized', message: 'Admin authorization required' } }, 401, origin);
  }
  if (user.aal !== 'aal2') {
    return json({
      error: {
        code: 'mfa_required',
        message: 'A second factor is required for administrative access',
      },
    }, 403, origin);
  }
  if (env.PROVIDER_DOCUMENTS_ENABLED !== 'true'
    && /^\/api\/v1\/admin\/(?:provider-documents\/|provider-claims\/[^/]+\/documents$)/i.test(url.pathname)) {
    return json({ error: { code: 'provider_documents_disabled', message: 'Provider documents are closed for the internal release' } }, 503, origin);
  }
  // Idempotency keys are client supplied and are intentionally stable across
  // retries. Scope the value to the authenticated administrator before it
  // reaches the database replay table, otherwise two admins reusing a common
  // key could suppress one another's mutation or receive the other's replay.
  const operationRequestId = await scopedAdminRequestId(requestId, user.id);
  const accessMatch=url.pathname.match(/^\/api\/v1\/admin\/provider-documents\/([a-f0-9-]{36})\/access$/i);
  if(accessMatch && request.method==='POST') {
    if(!isUuid(accessMatch[1])) return json({error:{code:'invalid_id'}},400,origin);
    const result=await documentAccess(accessMatch[1],user,rpc,env);
    return result.error ? json({error:{code:result.error}},409,origin) : json(result,200,origin);
  }
  if (/^\/api\/v1\/admin\/provider-applications(?:\/|$)/.test(url.pathname)) {
    return applicationResponse(request, rpc, user, true, (body, status) => json(body, status, origin), req => readJsonObject(req, 16384, origin));
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/research/cohort') {
    return json(await rpc.call('api_admin_pilot_cohort', {
      p_actor_user_id: user.id,
      p_action: 'summary',
    }, { admin: true }), 200, origin);
  }
  if (request.method === 'POST' && url.pathname === '/api/v1/admin/research/cohort/action') {
    const body = await readJsonObject(request, 4_096, origin);
    if (body instanceof Response) return body;
    if (typeof body.action !== 'string' || !['mark_invitations_released', 'start_test'].includes(body.action)) {
      return json({ error: { code: 'invalid_body', message: 'cohort action is invalid' } }, 400, origin);
    }
    const result = await rpc.call<Record<string, unknown>>('api_admin_pilot_cohort', {
      p_actor_user_id: user.id,
      p_action: body.action,
    }, { admin: true });
    if (typeof result.error === 'string') {
      return json({ error: { code: result.error, message: 'cohort is not ready for this action' } }, 409, origin);
    }
    return json(result, 200, origin);
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/analytics/clicks') {
    return json(await rpc.call('api_admin_offer_click_metrics', {
      p_days: parseBoundedInt(url.searchParams.get('days'), 30, 1, 365),
    }, { admin: true }), 200, origin);
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/analytics/usage') {
    return json(await rpc.call('api_admin_usage_totals', {
      p_days: parseBoundedInt(url.searchParams.get('days'), 30, 1, 365),
    }, { admin: true }), 200, origin);
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/research') {
    const kind = url.searchParams.get('kind');
    const status = (url.searchParams.get('status') ?? '').trim();
    if (kind !== 'feedback' && kind !== 'testers') {
      return json({ error: { code: 'invalid_kind', message: 'kind must be feedback or testers' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_research', {
      p_actor_user_id: user.id,
      p_action: kind === 'feedback' ? 'list_feedback' : 'list_testers',
      p_id: null,
      p_data: {
        status,
        limit: parseBoundedInt(url.searchParams.get('limit'), 100, 1, 200),
      },
    }, { admin: true }), 200, origin);
  }
  const researchMatch = url.pathname.match(/^\/api\/v1\/admin\/research\/(feedback|testers)\/([^/]+)\/status$/i);
  if (researchMatch && request.method === 'POST') {
    if (!isUuid(researchMatch[2])) {
      return json({ error: { code: 'invalid_id', message: 'research record id must be a UUID' } }, 400, origin);
    }
    const body = await readJsonObject(request, 4_096, origin);
    if (body instanceof Response) return body;
    const allowedStatuses = researchMatch[1].toLowerCase() === 'feedback'
      ? new Set(['new', 'reviewed', 'planned', 'resolved', 'dismissed'])
      : new Set(['pending', 'selected', 'invited', 'active', 'completed', 'withdrawn', 'rejected']);
    if (typeof body.status !== 'string' || !allowedStatuses.has(body.status)
      || (body.note !== undefined && (typeof body.note !== 'string' || body.note.length > 1_000))) {
      return json({ error: { code: 'invalid_body', message: 'status or note is invalid' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_research', {
      p_actor_user_id: user.id,
      p_action: researchMatch[1].toLowerCase() === 'feedback' ? 'update_feedback' : 'update_tester',
      p_id: researchMatch[2],
      p_data: { status: body.status, note: typeof body.note === 'string' ? body.note.trim() : '' },
    }, { admin: true }), 200, origin);
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/dashboard') {
    return json(await rpc.call('api_admin_dashboard', {}, { admin: true }), 200, origin);
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/normalization-queue') {
    const queueStatus = url.searchParams.get('status');
    const queueInputType = url.searchParams.get('input_type');
    const beforeCreatedAt = url.searchParams.get('before_created_at');
    const beforeId = url.searchParams.get('before_id');
    if (queueStatus && !['pending', 'resolved', 'ambiguous', 'no_match', 'failed'].includes(queueStatus)) {
      return json({ error: { code: 'invalid_status', message: 'normalization queue status is invalid' } }, 400, origin);
    }
    if (queueInputType && !['crawler', 'search', 'ocr', 'manual', 'import'].includes(queueInputType)) {
      return json({ error: { code: 'invalid_input_type', message: 'normalization input_type is invalid' } }, 400, origin);
    }
    if ((beforeCreatedAt && !beforeId) || (!beforeCreatedAt && beforeId) || (beforeId !== null && !isUuid(beforeId)) || (beforeCreatedAt !== null && Number.isNaN(Date.parse(beforeCreatedAt)))) {
      return json({ error: { code: 'invalid_cursor', message: 'before_created_at and before_id must be a valid pair' } }, 400, origin);
    }
    return json(
      await rpc.call<AdminNormalizationQueueRow[]>('api_admin_normalization_queue_v2', {
        p_status: queueStatus,
        p_input_type: queueInputType,
        p_limit: parseBoundedInt(url.searchParams.get('limit'), 50, 1, 200),
        p_before_created_at: beforeCreatedAt,
        p_before_id: beforeId,
      }, { admin: true }),
      200,
      origin,
    );
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/normalization-groups') {
    const groupStatus = url.searchParams.get('status');
    const query = url.searchParams.get('q')?.trim() ?? '';
    if (groupStatus && !['pending', 'ambiguous', 'no_match'].includes(groupStatus)) {
      return json({ error: { code: 'invalid_status', message: 'normalization group status is invalid' } }, 400, origin);
    }
    if (query.length > 200) {
      return json({ error: { code: 'invalid_query', message: 'normalization group query is too long' } }, 400, origin);
    }
    return json(
      await rpc.call<AdminNormalizationGroup[]>('api_admin_normalization_groups', {
        p_status: groupStatus,
        p_query: query || null,
        p_limit: parseBoundedInt(url.searchParams.get('limit'), 100, 1, 200),
        p_offset: parseBoundedInt(url.searchParams.get('offset'), 0, 0, 100000),
      }, { admin: true }),
      200,
      origin,
    );
  }
  if (request.method === 'POST' && url.pathname === '/api/v1/admin/normalization/reprocess-exact') {
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    const apply = body.apply === undefined ? false : body.apply;
    const limit = body.limit === undefined ? 100 : body.limit;
    if (typeof apply !== 'boolean'
      || typeof limit !== 'number'
      || !Number.isInteger(limit)
      || limit < 1
      || limit > 200) {
      return json({ error: { code: 'invalid_body', message: 'apply must be boolean and limit must be an integer between 1 and 200' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_reprocess_exact_normalizations', {
      p_reviewer_user_id: user.id,
      p_limit: limit,
      p_apply: apply,
      p_request_id: operationRequestId,
    }, { admin: true }), 200, origin);
  }
  const normalizationDetailMatch = url.pathname.match(/^\/api\/v1\/admin\/normalization\/([^/]+)$/i);
  if (normalizationDetailMatch && request.method === 'GET') {
    if (!isUuid(normalizationDetailMatch[1])) return json({ error: { code: 'invalid_id', message: 'normalization run id must be a UUID' } }, 400, origin);
    return json(
      sanitizePublicPayload(await rpc.call<AdminNormalizationDetail | null>('api_admin_normalization_detail', {
        p_normalization_run_id: normalizationDetailMatch[1],
        p_include_raw_payload: url.searchParams.get('include_payload') === 'true',
      }, { admin: true })),
      200,
      origin,
    );
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/raw-records') {
    return json(
      sanitizePublicPayload(await rpc.call('api_admin_raw_records', { p_limit: parseBoundedInt(url.searchParams.get('limit'), 50, 1, 200) }, { admin: true })),
      200,
      origin,
    );
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/catalog-items') {
    return json(
      await rpc.call<AdminCatalogItem[]>('api_admin_catalog_items', {
        p_query: url.searchParams.get('q'),
        p_limit: parseBoundedInt(url.searchParams.get('limit'), 25, 1, 100),
      }, { admin: true }),
      200,
      origin,
    );
  }
  const adminLookups: Record<string, { rpc: string; limit: number }> = {
    '/api/v1/admin/providers': { rpc: 'api_admin_providers', limit: 1000 },
    '/api/v1/admin/locations': { rpc: 'api_admin_locations', limit: 200 },
    '/api/v1/admin/offers': { rpc: 'api_admin_offers', limit: 200 },
    '/api/v1/admin/prices': { rpc: 'api_admin_prices', limit: 200 },
  };
  const lookup = adminLookups[url.pathname];
  if (request.method === 'GET' && lookup) {
    return json(sanitizePublicPayload(await rpc.call(lookup.rpc, { p_limit: parseBoundedInt(url.searchParams.get('limit'), 100, 1, lookup.limit) }, { admin: true })), 200, origin);
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/quality-issues') {
    return json(sanitizePublicPayload(await rpc.call<AdminQualityIssue[]>('api_admin_quality_issues', { p_status: url.searchParams.get('status'), p_limit: parseBoundedInt(url.searchParams.get('limit'), 100, 1, 200) }, { admin: true })), 200, origin);
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/alerts') {
    return json(sanitizePublicPayload(await rpc.call<AdminAlert[]>('api_admin_alerts', { p_status: url.searchParams.get('status'), p_limit: parseBoundedInt(url.searchParams.get('limit'), 100, 1, 200) }, { admin: true })), 200, origin);
  }
  const providerStatusMatch = url.pathname.match(/^\/api\/v1\/admin\/providers\/([^/]+)\/status$/i);
  if (providerStatusMatch && request.method === 'POST') {
    if (!isUuid(providerStatusMatch[1])) return json({ error: { code: 'invalid_id', message: 'provider id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (!['active', 'suspended'].includes(String(body.status))) {
      return json({ error: { code: 'invalid_body', message: 'status must be active or suspended' } }, 400, origin);
    }
    if (body.reason !== undefined && body.reason !== null && (typeof body.reason !== 'string' || body.reason.length > 1000)) {
      return json({ error: { code: 'invalid_body', message: 'reason must be at most 1000 characters' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_set_provider_status', {
      p_provider_brand_id: providerStatusMatch[1],
      p_status: body.status,
      p_reason: typeof body.reason === 'string' ? body.reason : null,
      p_reviewer_user_id: user.id,
      p_request_id: operationRequestId,
    }, { admin: true }), 200, origin);
  }
  const alertStatusMatch = url.pathname.match(/^\/api\/v1\/admin\/alerts\/([^/]+)\/status$/i);
  if (alertStatusMatch && request.method === 'POST') {
    if (!isUuid(alertStatusMatch[1])) return json({ error: { code: 'invalid_id', message: 'alert id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (!['acknowledged', 'resolved', 'ignored'].includes(String(body.status))) {
      return json({ error: { code: 'invalid_body', message: 'status must be acknowledged, resolved or ignored' } }, 400, origin);
    }
    if (body.reason !== undefined && body.reason !== null && (typeof body.reason !== 'string' || body.reason.length > 1000)) {
      return json({ error: { code: 'invalid_body', message: 'reason must be at most 1000 characters' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_update_alert_status', {
      p_alert_id: alertStatusMatch[1],
      p_status: body.status,
      p_reason: typeof body.reason === 'string' ? body.reason : null,
      p_reviewer_user_id: user.id,
      p_request_id: operationRequestId,
    }, { admin: true }), 200, origin);
  }
  const qualityStatusMatch = url.pathname.match(/^\/api\/v1\/admin\/quality-issues\/([^/]+)\/status$/i);
  if (qualityStatusMatch && request.method === 'POST') {
    if (!isUuid(qualityStatusMatch[1])) return json({ error: { code: 'invalid_id', message: 'quality issue id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (!['acknowledged', 'resolved', 'ignored'].includes(String(body.status))) {
      return json({ error: { code: 'invalid_body', message: 'status must be acknowledged, resolved or ignored' } }, 400, origin);
    }
    if (body.reason !== undefined && body.reason !== null && (typeof body.reason !== 'string' || body.reason.length > 1000)) {
      return json({ error: { code: 'invalid_body', message: 'reason must be at most 1000 characters' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_update_quality_issue_status', {
      p_issue_id: qualityStatusMatch[1],
      p_status: body.status,
      p_reason: typeof body.reason === 'string' ? body.reason : null,
      p_reviewer_user_id: user.id,
      p_request_id: operationRequestId,
    }, { admin: true }), 200, origin);
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/provider-claims') {
    return json(sanitizePublicPayload(await rpc.call('api_admin_provider_claims', { p_status: url.searchParams.get('status'), p_limit: parseBoundedInt(url.searchParams.get('limit'), 100, 1, 200) }, { admin: true })), 200, origin);
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/provider-change-requests') {
    return json(sanitizePublicPayload(await rpc.call('api_admin_provider_change_requests', { p_status: url.searchParams.get('status'), p_limit: parseBoundedInt(url.searchParams.get('limit'), 100, 1, 200) }, { admin: true })), 200, origin);
  }
  if (request.method === 'GET' && url.pathname === '/api/v1/admin/provider-price-proposals') {
    return json(sanitizePublicPayload(await rpc.call('api_server_admin_provider_price_proposals', {
      p_status: url.searchParams.get('status') ?? 'pending',
      p_limit: parseBoundedInt(url.searchParams.get('limit'), 100, 1, 200),
    }, { admin: true })), 200, origin);
  }
  const providerPriceReviewMatch = url.pathname.match(/^\/api\/v1\/admin\/provider-price-proposals\/([^/]+)\/review$/i);
  if (providerPriceReviewMatch && request.method === 'POST') {
    if (!isUuid(providerPriceReviewMatch[1])) return json({ error: { code: 'invalid_id', message: 'proposal id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (body.decision !== 'approved' && body.decision !== 'rejected') {
      return json({ error: { code: 'invalid_body', message: 'decision must be approved or rejected' } }, 400, origin);
    }
    if (typeof body.reason !== 'string' || body.reason.trim().length < 5 || body.reason.length > 2000) {
      return json({ error: { code: 'invalid_body', message: 'a review reason between 5 and 2000 characters is required' } }, 400, origin);
    }
    return json(await rpc.call('api_server_admin_review_provider_price_proposal', {
      p_proposal_id: providerPriceReviewMatch[1],
      p_decision: body.decision,
      p_reviewer_user_id: user.id,
      p_reason: body.reason.trim(),
    }, { admin: true }), 200, origin);
  }
  const providerClaimDocumentsMatch = url.pathname.match(/^\/api\/v1\/admin\/provider-claims\/([^/]+)\/documents$/i);
  if (providerClaimDocumentsMatch && request.method === 'GET') {
    if (!isUuid(providerClaimDocumentsMatch[1])) return json({ error: { code: 'invalid_id', message: 'claim id must be a UUID' } }, 400, origin);
    return json(sanitizePublicPayload(await rpc.call('api_admin_provider_claim_documents', {
      p_claim_id: providerClaimDocumentsMatch[1],
    }, { admin: true })), 200, origin);
  }
  const providerDocumentReviewMatch = url.pathname.match(/^\/api\/v1\/admin\/provider-documents\/([^/]+)\/review$/i);
  if (providerDocumentReviewMatch && request.method === 'POST') {
    if (!isUuid(providerDocumentReviewMatch[1])) return json({ error: { code: 'invalid_id', message: 'document id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (body.decision !== 'accepted' && body.decision !== 'rejected') {
      return json({ error: { code: 'invalid_body', message: 'decision must be accepted or rejected' } }, 400, origin);
    }
    if (body.decision === 'rejected' && (typeof body.reason !== 'string' || body.reason.trim().length === 0)) {
      return json({ error: { code: 'invalid_body', message: 'a rejection reason is required' } }, 400, origin);
    }
    if (body.reason !== undefined && body.reason !== null && (typeof body.reason !== 'string' || body.reason.length > 2000)) {
      return json({ error: { code: 'invalid_body', message: 'reason must be at most 2000 characters' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_review_provider_document', {
      p_document_id: providerDocumentReviewMatch[1],
      p_decision: body.decision,
      p_reviewer_user_id: user.id,
      p_reason: typeof body.reason === 'string' ? body.reason : null,
    }, { admin: true }), 200, origin);
  }
  const providerClaimReviewMatch = url.pathname.match(/^\/api\/v1\/admin\/provider-claims\/([^/]+)\/review$/i);
  if (providerClaimReviewMatch && request.method === 'POST') {
    if (!isUuid(providerClaimReviewMatch[1])) return json({ error: { code: 'invalid_id', message: 'claim id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (body.decision !== 'approved' && body.decision !== 'rejected') {
      return json({ error: { code: 'invalid_body', message: 'decision must be approved or rejected' } }, 400, origin);
    }
    if (body.reason !== undefined && body.reason !== null && (typeof body.reason !== 'string' || body.reason.length > 2000)) {
      return json({ error: { code: 'invalid_body', message: 'reason must be at most 2000 characters' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_review_provider_claim', {
      p_claim_id: providerClaimReviewMatch[1],
      p_decision: body.decision,
      p_reviewer_user_id: user.id,
      p_reason: typeof body.reason === 'string' ? body.reason : null,
      p_operation_request_id: operationRequestId,
    }, { admin: true }), 200, origin);
  }
  const providerClaimRevokeMatch = url.pathname.match(/^\/api\/v1\/admin\/provider-claims\/([^/]+)\/revoke$/i);
  if (providerClaimRevokeMatch && request.method === 'POST') {
    if (!isUuid(providerClaimRevokeMatch[1])) return json({ error: { code: 'invalid_id', message: 'claim id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (typeof body.reason !== 'string' || body.reason.trim().length === 0 || body.reason.length > 2000) {
      return json({ error: { code: 'invalid_body', message: 'a revocation reason of at most 2000 characters is required' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_revoke_provider_claim', {
      p_claim_id: providerClaimRevokeMatch[1],
      p_reviewer_user_id: user.id,
      p_reason: body.reason,
      p_operation_request_id: operationRequestId,
    }, { admin: true }), 200, origin);
  }
  const providerChangeReviewMatch = url.pathname.match(/^\/api\/v1\/admin\/provider-change-requests\/([^/]+)\/review$/i);
  if (providerChangeReviewMatch && request.method === 'POST') {
    if (!isUuid(providerChangeReviewMatch[1])) return json({ error: { code: 'invalid_id', message: 'change request id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (body.decision !== 'approved' && body.decision !== 'rejected') {
      return json({ error: { code: 'invalid_body', message: 'decision must be approved or rejected' } }, 400, origin);
    }
    if (body.reason !== undefined && body.reason !== null && (typeof body.reason !== 'string' || body.reason.length > 2000)) {
      return json({ error: { code: 'invalid_body', message: 'reason must be at most 2000 characters' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_review_provider_change', {
      p_request_id: providerChangeReviewMatch[1],
      p_decision: body.decision,
      p_reviewer_user_id: user.id,
      p_reason: typeof body.reason === 'string' ? body.reason : null,
      p_operation_request_id: operationRequestId,
    }, { admin: true }), 200, origin);
  }
  const resolveMatch = url.pathname.match(/^\/api\/v1\/admin\/normalization\/([^/]+)\/resolve$/i);
  if (resolveMatch && request.method === 'POST') {
    if (!isUuid(resolveMatch[1])) return json({ error: { code: 'invalid_id', message: 'normalization run id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (typeof body.selected_item_id !== 'string' || !isUuid(body.selected_item_id) || typeof body.alias !== 'string' || body.alias.trim().length === 0 || body.alias.length > 200) {
      return json({ error: { code: 'invalid_body', message: 'selected_item_id and alias are required' } }, 400, origin);
    }
    if (typeof body.provider_brand_id === 'string' && !isUuid(body.provider_brand_id)) {
      return json({ error: { code: 'invalid_body', message: 'provider_brand_id must be a UUID' } }, 400, origin);
    }
    if (typeof body.reason === 'string' && body.reason.length > 1000) {
      return json({ error: { code: 'invalid_body', message: 'reason is too long' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_update_alias', {
      p_normalization_run_id: resolveMatch[1],
      p_selected_item_id: body.selected_item_id,
      p_alias: body.alias,
      p_provider_brand_id: typeof body.provider_brand_id === 'string' ? body.provider_brand_id : null,
      p_reason: typeof body.reason === 'string' ? body.reason : 'Manual admin review',
      p_reviewer_user_id: user.id,
      p_request_id: operationRequestId,
    }, { admin: true }), 200, origin);
  }
  const manualCandidateMatch = url.pathname.match(/^\/api\/v1\/admin\/normalization\/([^/]+)\/candidates$/i);
  if (manualCandidateMatch && request.method === 'POST') {
    if (!isUuid(manualCandidateMatch[1])) return json({ error: { code: 'invalid_id', message: 'normalization run id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (typeof body.catalog_item_id !== 'string' || !isUuid(body.catalog_item_id) || typeof body.reason !== 'string' || body.reason.trim().length === 0 || body.reason.length > 1000) {
      return json({ error: { code: 'invalid_body', message: 'catalog_item_id and a reason of at most 1000 characters are required' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_add_manual_candidate', {
      p_normalization_run_id: manualCandidateMatch[1],
      p_catalog_item_id: body.catalog_item_id,
      p_reviewer_user_id: user.id,
      p_reason: body.reason.trim(),
      p_request_id: operationRequestId,
    }, { admin: true }), 200, origin);
  }
  const reviewMatch = url.pathname.match(/^\/api\/v1\/admin\/normalization\/([^/]+)\/review$/i);
  if (reviewMatch && request.method === 'POST') {
    if (!isUuid(reviewMatch[1])) return json({ error: { code: 'invalid_id', message: 'normalization run id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (body.decision !== 'approve_candidate' && body.decision !== 'no_match') {
      return json({ error: { code: 'invalid_body', message: 'decision must be approve_candidate or no_match' } }, 400, origin);
    }
    if (body.decision === 'approve_candidate' && (typeof body.selected_candidate_id !== 'string' || !isUuid(body.selected_candidate_id))) {
      return json({ error: { code: 'invalid_body', message: 'selected_candidate_id is required for approval' } }, 400, origin);
    }
    if (body.decision === 'no_match' && (body.reason === undefined || typeof body.reason !== 'string' || body.reason.trim().length === 0)) {
      return json({ error: { code: 'invalid_body', message: 'a reason is required for no_match' } }, 400, origin);
    }
    if (body.alias !== undefined && body.alias !== null && (typeof body.alias !== 'string' || body.alias.trim().length === 0 || body.alias.length > 200)) {
      return json({ error: { code: 'invalid_body', message: 'alias must be at most 200 characters' } }, 400, origin);
    }
    if (body.reason !== undefined && body.reason !== null && (typeof body.reason !== 'string' || body.reason.length > 1000)) {
      return json({ error: { code: 'invalid_body', message: 'reason must be at most 1000 characters' } }, 400, origin);
    }
    return json(await rpc.call('api_admin_review_normalization', {
      p_normalization_run_id: reviewMatch[1],
      p_decision: body.decision,
      p_selected_candidate_id: typeof body.selected_candidate_id === 'string' ? body.selected_candidate_id : null,
      p_alias: typeof body.alias === 'string' ? body.alias : null,
      p_reason: typeof body.reason === 'string' ? body.reason : null,
      p_reviewer_user_id: user.id,
      p_request_id: operationRequestId,
    }, { admin: true }), 200, origin);
  }
  return json({ error: { code: 'not_found', message: 'Admin route not found' } }, 404, origin);
}

interface AuthenticatedUser extends AdminUser {
  /** Supabase's validated JWT assurance level; missing claims are aal1. */
  aal: 'aal1' | 'aal2';
}

async function providerResponse(
  request: Request,
  url: URL,
  env: Env,
  rpc: RpcClient,
  origin: string,
  authenticateUser: (request: Request, env: Env) => Promise<AuthenticatedUser | null>,
): Promise<Response> {
  const user = await authenticateUser(request, env);
  if (!user) return json({ error: { code: 'unauthorized', message: 'Provider authorization required' } }, 401, origin);
  // Provider claims and memberships reveal account relationships and lead to
  // privileged mutations. Require the stepped-up session for the whole
  // surface; MFA enrollment state comes from Supabase Auth, not these RPCs.
  if (user.aal !== 'aal2') {
    return json({
      error: {
        code: 'mfa_required',
        message: 'A second factor is required for provider access',
      },
    }, 403, origin);
  }
  if (env.PROVIDER_DOCUMENTS_ENABLED !== 'true'
    && /^\/api\/v1\/provider\/claims\/[^/]+\/documents$/i.test(url.pathname)) {
    return json({ error: { code: 'provider_documents_disabled', message: 'Provider documents are closed for the internal release' } }, 503, origin);
  }
  const providerContext = { p_actor_user_id: user.id, p_actor_aal: user.aal };
  if (/^\/api\/v1\/provider\/applications(?:\/|$)/.test(url.pathname)) {
    return applicationResponse(request, rpc, user, false, (body, status) => json(body, status, origin), req => readJsonObject(req, 16384, origin));
  }
  const rpcOptions = { admin: true };

  if (url.pathname === '/api/v1/provider/analytics/clicks' && request.method === 'GET') {
    return json(await rpc.call('api_server_provider_offer_click_metrics', {
      ...providerContext,
      p_days: parseBoundedInt(url.searchParams.get('days'), 30, 1, 365),
    }, rpcOptions), 200, origin);
  }

  if (url.pathname === '/api/v1/provider/claims' && request.method === 'GET') {
    return json({ items: await rpc.call('api_server_provider_my_claims', {
      ...providerContext,
      p_status: url.searchParams.get('status'),
      p_limit: parseBoundedInt(url.searchParams.get('limit'), 50, 1, 100),
    }, rpcOptions) }, 200, origin);
  }
  if (url.pathname === '/api/v1/provider/memberships' && request.method === 'GET') {
    return json({ items: await rpc.call('api_server_provider_my_memberships', {
      ...providerContext,
      p_status: url.searchParams.get('status'),
      p_limit: parseBoundedInt(url.searchParams.get('limit'), 100, 1, 200),
    }, rpcOptions) }, 200, origin);
  }
  if (url.pathname === '/api/v1/provider/price-scopes' && request.method === 'GET') {
    return json({ items: await rpc.call('api_server_provider_manageable_price_scopes', {
      ...providerContext,
      p_limit: parseBoundedInt(url.searchParams.get('limit'), 200, 1, 500),
    }, rpcOptions) }, 200, origin);
  }
  if (url.pathname === '/api/v1/provider/price-proposals' && request.method === 'GET') {
    return json({ items: await rpc.call('api_server_provider_my_price_proposals', {
      ...providerContext,
      p_limit: parseBoundedInt(url.searchParams.get('limit'), 100, 1, 200),
    }, rpcOptions) }, 200, origin);
  }
  if (url.pathname === '/api/v1/provider/price-proposals' && request.method === 'POST') {
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    const priceTypes = ['regular', 'online', 'promo', 'member', 'cash', 'from', 'insurance', 'other'];
    const channels = ['any', 'web', 'in_person', 'app', 'phone', 'whatsapp', 'partner'];
    if (!isUuidValue(body.offer_scope_id)
      || typeof body.price_type !== 'string' || !priceTypes.includes(body.price_type)
      || typeof body.channel !== 'string' || !channels.includes(body.channel)
      || typeof body.price_key !== 'string' || body.price_key.trim().length < 1 || body.price_key.length > 100
      || !Number.isSafeInteger(body.amount_minor) || Number(body.amount_minor) <= 0
      || typeof body.currency !== 'string' || !/^[A-Z]{3}$/.test(body.currency)
      || (body.conditions !== undefined && !isRecord(body.conditions))
      || typeof body.reason !== 'string' || body.reason.trim().length < 5 || body.reason.length > 1500) {
      return json({ error: { code: 'invalid_body', message: 'Revisa servicio, tipo de precio, importe, moneda y motivo.' } }, 400, origin);
    }
    if (body.source_url !== undefined && body.source_url !== null && body.source_url !== '') {
      if (typeof body.source_url !== 'string' || body.source_url.length > 1000) {
        return json({ error: { code: 'invalid_body', message: 'La fuente debe ser una dirección HTTPS válida.' } }, 400, origin);
      }
      try {
        const source = new URL(body.source_url);
        if (source.protocol !== 'https:' || source.username || source.password) throw new Error();
      } catch {
        return json({ error: { code: 'invalid_body', message: 'La fuente debe ser una dirección HTTPS válida.' } }, 400, origin);
      }
    }
    return json(await rpc.call('api_server_provider_create_price_proposal', {
      ...providerContext,
      p_offer_scope_id: body.offer_scope_id,
      p_price_type: body.price_type,
      p_channel: body.channel,
      p_price_key: body.price_key.trim(),
      p_amount_minor: body.amount_minor,
      p_currency: body.currency,
      p_conditions: isRecord(body.conditions) ? body.conditions : {},
      p_source_url: typeof body.source_url === 'string' ? body.source_url : null,
      p_reason: body.reason.trim(),
    }, rpcOptions), 201, origin);
  }

  if (url.pathname === '/api/v1/provider/claims' && request.method === 'POST') {
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (typeof body.scope_type !== 'string' || !['brand', 'location'].includes(body.scope_type)) {
      return json({ error: { code: 'invalid_body', message: 'scope_type must be brand or location' } }, 400, origin);
    }
    if (!isUuidValue(body.provider_brand_id) || !isUuidValue(body.organization_id)) {
      return json({ error: { code: 'invalid_body', message: 'provider_brand_id and organization_id are required UUIDs' } }, 400, origin);
    }
    if (body.provider_location_id !== undefined && body.provider_location_id !== null && !isUuidValue(body.provider_location_id)) {
      return json({ error: { code: 'invalid_body', message: 'provider_location_id must be a UUID' } }, 400, origin);
    }
    if (typeof body.requested_role !== 'string' || !['brand_admin', 'location_manager', 'editor', 'read_only'].includes(body.requested_role)) {
      return json({ error: { code: 'invalid_body', message: 'requested_role is invalid' } }, 400, origin);
    }
    if (typeof body.relationship_type !== 'string' || !['owner', 'operator', 'franchisee', 'billing_entity', 'tenant', 'other'].includes(body.relationship_type)) {
      return json({ error: { code: 'invalid_body', message: 'relationship_type is invalid' } }, 400, origin);
    }
    if (body.reason !== undefined && body.reason !== null && (typeof body.reason !== 'string' || body.reason.length > 2000)) {
      return json({ error: { code: 'invalid_body', message: 'reason must be at most 2000 characters' } }, 400, origin);
    }
    return json(await rpc.call('api_server_provider_create_claim', {
      ...providerContext,
      p_scope_type: body.scope_type,
      p_provider_brand_id: body.provider_brand_id,
      p_provider_location_id: body.provider_location_id ?? null,
      p_organization_id: body.organization_id,
      p_requested_role: body.requested_role,
      p_relationship_type: body.relationship_type,
      p_reason: typeof body.reason === 'string' ? body.reason : null,
      p_evidence_metadata: isRecord(body.evidence_metadata) ? body.evidence_metadata : {},
    }, rpcOptions), 201, origin);
  }

  const documentMatch = url.pathname.match(/^\/api\/v1\/provider\/claims\/([^/]+)\/documents$/i);
  if (documentMatch && request.method === 'POST') {
    if (!isUuid(documentMatch[1])) return json({ error: { code: 'invalid_id', message: 'claim id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (typeof body.document_type !== 'string' || typeof body.object_key !== 'string' || typeof body.sha256 !== 'string') {
      return json({ error: { code: 'invalid_body', message: 'document_type, object_key and sha256 are required' } }, 400, origin);
    }
    return json(await rpc.call('api_server_provider_add_claim_document', {
      ...providerContext,
      p_claim_id: documentMatch[1],
      p_document_type: body.document_type,
      p_object_key: body.object_key,
      p_sha256: body.sha256,
      p_metadata: isRecord(body.metadata) ? body.metadata : {},
    }, rpcOptions), 201, origin);
  }

  const memberMatch = url.pathname.match(/^\/api\/v1\/provider\/claims\/([^/]+)\/members$/i);
  if (memberMatch && request.method === 'POST') {
    if (!isUuid(memberMatch[1])) return json({ error: { code: 'invalid_id', message: 'claim id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (!isUuidValue(body.user_id) || typeof body.role !== 'string' || !['brand_admin', 'location_manager', 'editor', 'read_only'].includes(body.role)) {
      return json({ error: { code: 'invalid_body', message: 'user_id and a valid role are required' } }, 400, origin);
    }
    if (body.provider_location_id !== undefined && body.provider_location_id !== null && !isUuidValue(body.provider_location_id)) {
      return json({ error: { code: 'invalid_body', message: 'provider_location_id must be a UUID' } }, 400, origin);
    }
    return json(await rpc.call('api_server_provider_invite_member', {
      ...providerContext,
      p_claim_id: memberMatch[1],
      p_user_id: body.user_id,
      p_role: body.role,
      p_provider_location_id: body.provider_location_id ?? null,
    }, rpcOptions), 201, origin);
  }

  const profileMatch = url.pathname.match(/^\/api\/v1\/provider\/locations\/([^/]+)\/profile$/i);
  if (profileMatch && request.method === 'PATCH') {
    if (!isUuid(profileMatch[1])) return json({ error: { code: 'invalid_id', message: 'location id must be a UUID' } }, 400, origin);
    const body = await readJsonObject(request, 16_384, origin);
    if (body instanceof Response) return body;
    if (!isUuidValue(body.claim_id) || !isRecord(body.changes)) {
      return json({ error: { code: 'invalid_body', message: 'claim_id and changes object are required' } }, 400, origin);
    }
    return json(await rpc.call('api_server_provider_submit_location_change', {
      ...providerContext,
      p_claim_id: body.claim_id,
      p_provider_location_id: profileMatch[1],
      p_changes: body.changes,
    }, rpcOptions), 202, origin);
  }
  const membershipAcceptMatch = url.pathname.match(/^\/api\/v1\/provider\/memberships\/([^/]+)\/accept$/i);
  if (membershipAcceptMatch && request.method === 'POST') {
    if (!isUuid(membershipAcceptMatch[1])) return json({ error: { code: 'invalid_id', message: 'membership id must be a UUID' } }, 400, origin);
    return json(await rpc.call('api_server_provider_accept_membership', {
      ...providerContext,
      p_membership_id: membershipAcceptMatch[1],
    }, rpcOptions), 200, origin);
  }

  return json({ error: { code: 'not_found', message: 'Provider route not found' } }, 404, origin);
}

async function verifyAdmin(request: Request, env: Env): Promise<AdminUser | null> {
  const user = await verifyUser(request, env);
  if (!user) {
    console.warn(JSON.stringify({ event: 'admin_auth_rejected', reason: 'user_validation_failed' }));
    return null;
  }
  const allowedIds = new Set((env.ADMIN_USER_IDS ?? '').split(',').map((value) => value.trim().toLowerCase()).filter(isUuid));
  if (allowedIds.size === 0) {
    console.warn(JSON.stringify({ event: 'admin_auth_rejected', reason: 'allowlist_empty' }));
    return null;
  }
  if (!allowedIds.has(user.id.toLowerCase())) {
    console.warn(JSON.stringify({ event: 'admin_auth_rejected', reason: 'user_not_allowlisted' }));
    return null;
  }
  return { id: user.id, aal: user.aal };
}

function rejectAuth(reason: string): null {
  // Reasons are deliberately coarse and contain no account identifiers or
  // bearer material; they only help local operators diagnose a 401.
  console.warn(JSON.stringify({ event: 'auth_rejected', reason }));
  return null;
}

async function verifyUser(request: Request, env: Env): Promise<AuthenticatedUser | null> {
  const authorization = request.headers.get('authorization') ?? '';
  const match = authorization.match(/^Bearer\s+([^\s]+)$/i);
  const publishableKey = env.SUPABASE_PUBLISHABLE_KEY ?? env.SUPABASE_ANON_KEY;
  // Supabase access tokens are small JWTs. Reject oversized bearer headers
  // before forwarding or base64-decoding attacker-controlled input.
  if (!match || match[1].length > 8_192 || !env.SUPABASE_URL || !publishableKey) return rejectAuth('missing_or_invalid_bearer_config');
  let supabaseBaseUrl: URL;
  try {
    supabaseBaseUrl = new URL(env.SUPABASE_URL);
    const localDevelopment = supabaseBaseUrl.protocol === 'http:'
      && (supabaseBaseUrl.hostname === 'localhost' || supabaseBaseUrl.hostname === '127.0.0.1' || supabaseBaseUrl.hostname === '::1')
      && (env.APP_ENV === 'development' || env.APP_ENV === 'test');
    if (supabaseBaseUrl.protocol !== 'https:' && !localDevelopment) return rejectAuth('invalid_supabase_transport');
    if (supabaseBaseUrl.username || supabaseBaseUrl.password || supabaseBaseUrl.search || supabaseBaseUrl.hash
      || (supabaseBaseUrl.pathname !== '' && supabaseBaseUrl.pathname !== '/')
      || (supabaseBaseUrl.protocol === 'https:' && supabaseBaseUrl.port && supabaseBaseUrl.port !== '443')) return rejectAuth('invalid_supabase_url');
  } catch {
    return rejectAuth('invalid_supabase_url');
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 5000);
  try {
    let response: Response;
    try {
      response = await fetch(new URL('/auth/v1/user', supabaseBaseUrl).toString(), {
        headers: { apikey: publishableKey, Authorization: `Bearer ${match[1]}` },
        // Authentication responses must never be cached or followed to an
        // untrusted host with a bearer token in flight.
        // workerd supports manual redirects, not the browser-only `error`
        // mode. A manual 3xx is non-ok below and is never followed.
        redirect: 'manual',
        cache: 'no-store',
        signal: controller.signal,
      });
    } catch {
      return rejectAuth('auth_fetch_failed');
    }
    if (!response.ok) {
      try { await response.body?.cancel(); } catch { /* best-effort cleanup */ }
      return rejectAuth('auth_user_rejected');
    }
    const user = JSON.parse(await readBoundedResponseText(response, AUTH_USER_MAX_RESPONSE_BYTES)) as { id?: unknown; is_anonymous?: unknown; factors?: unknown };
    if (typeof user.id !== 'string' || !isUuid(user.id)) return rejectAuth('invalid_auth_user');
    // Supabase can issue an AAL2 token to an anonymous identity that enrolled
    // a factor. That proves possession of the factor, but it is not a
    // verified provider account and must not reach either admin or provider
    // surfaces. Fail closed when the Auth response omits the field as well:
    // accepting an unknown identity type would turn a future Auth response
    // shape change into a privilege bypass. The value comes from Auth's
    // validated /user response, never from a client-supplied claim.
    if (user.is_anonymous !== false) return rejectAuth('anonymous_or_unknown_identity');
    const aal = readJwtAal(match[1]);
    if (aal !== 'aal2') return { id: user.id, aal };
    // Match Auth's actual listFactors contract: it calls getUser() and reads
    // top-level user.factors. There is no PostgREST /auth/factors endpoint.
    // This fresh, token-validated response belongs to the current user;
    // user_metadata and JWT factor claims are never used as enrollment proof.
    // A stale aal2 token with a removed/unverified TOTP factor fails closed.
    const hasVerifiedFactor = Array.isArray(user.factors)
      && user.factors.some((factor) => isRecord(factor)
        && isUuidValue(factor.id)
        && factor.factor_type === 'totp'
        && factor.status === 'verified');
    return { id: user.id, aal: hasVerifiedFactor ? 'aal2' : 'aal1' };
  } catch (error) {
    const reason = error instanceof SyntaxError
      ? 'auth_response_invalid_json'
      : error instanceof Error && error.message === 'unsupported auth response encoding'
        ? 'auth_response_unsupported_encoding'
        : error instanceof Error && error.message === 'auth response length mismatch'
          ? 'auth_response_length_mismatch'
          : error instanceof Error && error.message === 'auth response exceeds limit'
            ? 'auth_response_too_large'
            : 'auth_validation_error';
    return rejectAuth(reason);
  } finally {
    clearTimeout(timer);
  }
}

/**
 * `/auth/v1/user` validates the bearer token. We only inspect the validated
 * token's `aal` claim here to enforce the provider step-up policy; no client
 * supplied role is trusted. An absent/malformed claim is deliberately aal1.
 */
function readJwtAal(token: string): 'aal1' | 'aal2' {
  const parts = token.split('.');
  if (parts.length !== 3) return 'aal1';
  try {
    const encoded = parts[1].replace(/-/g, '+').replace(/_/g, '/');
    const padded = encoded.padEnd(Math.ceil(encoded.length / 4) * 4, '=');
    const payload = JSON.parse(atob(padded)) as { aal?: unknown };
    return payload.aal === 'aal2' ? 'aal2' : 'aal1';
  } catch {
    return 'aal1';
  }
}

function groupSearchRows(rows: SearchRow[]) {
  type GroupedOffer = {
    id: string;
    provider: Record<string, unknown>;
    location: Record<string, unknown> | null;
    distance_meters: number | null;
    price: Record<string, unknown> | null;
    prices: Map<string, Record<string, unknown>>;
    source: Record<string, unknown> | null;
  };
  // The RPC result is typed at compile time only; a bad row from an
  // unexpectedly changed view or poisoned catalog must not crash the public
  // endpoint or emit unbounded text. Keep the response bounded even if the
  // database-side limit is accidentally removed.
  const safeRows = (Array.isArray(rows) ? rows : [])
    .map(normalizeSearchRow)
    .filter((row): row is SearchRow => row !== null)
    .slice(0, 500);
  const concreteOfferKeys = new Set(
    safeRows
      .filter((row) => row.provider_location_id !== null)
      .map((row) => `${row.service_id}:${row.offer_id}`),
  );
  const services = new Map<string, { service: Record<string, unknown>; offers: Map<string, GroupedOffer> }>();
  for (const row of safeRows) {
    // A brand-level fallback with no price is not useful when the same offer
    // already has a concrete branch row. It otherwise renders as a duplicate
    // card pointing to the same source URL.
    if (
      row.provider_location_id === null &&
      row.amount_minor === null &&
      concreteOfferKeys.has(`${row.service_id}:${row.offer_id}`)
    ) {
      continue;
    }
    const existing = services.get(row.service_id) ?? {
      service: {
        id: row.service_id,
        display_name: row.display_name,
        matched_term: row.matched_term,
        term_source: row.term_source,
        confidence: row.confidence,
      },
      offers: new Map<string, GroupedOffer>(),
    };
    const offerKey = `${row.offer_id}:${row.provider_location_id ?? 'brand'}`;
    const offer = existing.offers.get(offerKey) ?? {
      id: row.offer_id,
      provider: { id: row.provider_brand_id, name: row.provider_name },
      location: row.provider_location_id ? {
        id: row.provider_location_id,
        name: row.provider_location_name,
        latitude: row.latitude,
        longitude: row.longitude,
      } : null,
      distance_meters: row.distance_meters,
      price: null,
      prices: new Map<string, Record<string, unknown>>(),
      source: sanitizeOfferSource(row),
    };
    if (row.amount_minor !== null) {
      const price = {
        type: row.price_type,
        key: row.price_key,
        amount_minor: row.amount_minor,
        currency: row.currency,
        last_seen_at: row.price_last_seen_at,
      };
      const priceKey = `${row.price_type ?? 'unknown'}:${row.price_key ?? 'default'}`;
      offer.prices.set(priceKey, price);
      offer.price ??= price;
    }
    existing.offers.set(offerKey, offer);
    services.set(row.service_id, existing);
  }
  return [...services.values()].map((entry) => ({
    service: entry.service,
    offers: [...entry.offers.values()].map((offer) => ({
      id: offer.id,
      provider: offer.provider,
      location: offer.location,
      distance_meters: offer.distance_meters,
      price: offer.price,
      prices: [...offer.prices.values()],
      source: offer.source,
    })),
  }));
}

function normalizeSearchRow(value: unknown): SearchRow | null {
  if (!isRecord(value)
    || !isUuidValue(value.service_id)
    || !isUuidValue(value.offer_id)
    || !isUuidValue(value.provider_brand_id)) return null;
  const locationId = value.provider_location_id === null || value.provider_location_id === undefined
    ? null
    : isUuidValue(value.provider_location_id) ? value.provider_location_id : null;
  const latitude = boundedNumber(value.latitude, -90, 90);
  const longitude = boundedNumber(value.longitude, -180, 180);
  const amount = numberValue(value.amount_minor);
  return {
    service_id: value.service_id,
    display_name: safePublicText(value.display_name, 500),
    matched_term: safePublicText(value.matched_term, 500),
    term_source: safePublicText(value.term_source, 100),
    confidence: clampUnit(numberValue(value.confidence) ?? 0),
    offer_id: value.offer_id,
    provider_brand_id: value.provider_brand_id,
    provider_name: safePublicText(value.provider_name, 300) || 'Proveedor',
    provider_location_id: locationId,
    provider_location_name: locationId ? safePublicText(value.provider_location_name, 300) : null,
    latitude,
    longitude,
    distance_meters: boundedNumber(value.distance_meters, 0, 100_000_000),
    source_url: safeHttpUrl(value.source_url),
    study_url: safeHttpUrl(value.study_url),
    location_url: safeHttpUrl(value.location_url),
    booking_url: safeHttpUrl(value.booking_url),
    link_capability: stringValue(value.link_capability),
    price_type: safePublicText(value.price_type, 100) || null,
    price_key: safePublicText(value.price_key, 100) || null,
    amount_minor: amount !== null && amount >= 0 && amount <= 1_000_000_000_000 ? amount : null,
    currency: safePublicText(value.currency, 3) || null,
    price_last_seen_at: safePublicText(value.price_last_seen_at, 80) || null,
  };
}

function boundedNumber(value: unknown, min: number, max: number): number | null {
  const number = numberValue(value);
  return number !== null && number >= min && number <= max ? number : null;
}

function groupResolutionCandidates(candidates: ResolutionCandidate[]) {
  return candidates
    .filter((candidate): candidate is ResolutionCandidate => isRecord(candidate) && isUuidValue(candidate.service_id))
    .slice(0, 20)
    .map((candidate) => ({
      service: {
        id: candidate.service_id,
        display_name: safePublicText(candidate.display_name, 500),
        matched_term: safePublicText(candidate.matched_term, 500),
        term_source: safePublicText(candidate.term_source, 100),
        confidence: clampUnit(numberValue(candidate.confidence) ?? 0),
        resolution_status: candidate.resolution_status === 'resolved' ? 'resolved' : 'ambiguous',
      },
      offers: (Array.isArray(candidate.offers) ? candidate.offers.filter(isRecord) : []).slice(0, 100).map((offer) => ({
      id: stringValue(offer.offer_id) ?? 'offer',
      provider: {
        id: stringValue(offer.provider_brand_id),
        name: stringValue(offer.provider_name) ?? 'Proveedor',
      },
      location: stringValue(offer.provider_location_id)
        ? {
            id: stringValue(offer.provider_location_id),
            name: stringValue(offer.provider_location_name),
            latitude: numberValue(offer.latitude),
            longitude: numberValue(offer.longitude),
          }
        : null,
      distance_meters: numberValue(offer.distance_meters),
      price: numberValue(offer.amount_minor) === null
        ? null
        : {
            type: stringValue(offer.price_type),
            key: stringValue(offer.price_key),
            amount_minor: numberValue(offer.amount_minor),
            currency: stringValue(offer.currency),
            last_seen_at: stringValue(offer.price_last_seen_at),
          },
      prices: [],
      source: sanitizeOfferSource(offer),
      })),
    }));
}

function stringValue(value: unknown): string | null {
  return typeof value === 'string' && value.trim() !== '' ? value : null;
}

function safeHttpUrl(value: unknown): string | null {
  const raw = stringValue(value);
  if (!raw || raw.length > 4_096) return null;
  try {
    const parsed = new URL(raw);
    // Source links are untrusted ingested data. Only expose canonical HTTPS
    // origins; an HTTP link could be modified in transit and an alternate
    // port can target a local/admin service when opened by an operator.
    if (parsed.protocol !== 'https:' || (parsed.port && parsed.port !== '443') || !isPublicHost(parsed.hostname)) return null;
    if (parsed.username || parsed.password) return null;
    // Query strings and fragments may contain signed URLs, access tokens or
    // tracking identifiers. Public/admin screens only need the canonical
    // source location, never retrieval credentials.
    parsed.search = '';
    parsed.hash = '';
    return parsed.toString();
  } catch {
    return null;
  }
}

function isPublicHost(hostname: string): boolean {
  const host = hostname.toLowerCase().replace(/\.$/, '');
  if (!host || host === 'localhost' || host.endsWith('.localhost')
    || host.endsWith('.local') || host.endsWith('.internal') || host.endsWith('.home.arpa')
    || /[^\x00-\x7f]/.test(host)) return false;
  const ipv4 = /^(\d+)\.(\d+)\.(\d+)\.(\d+)$/.exec(host);
  if (ipv4) {
    const octets = ipv4.slice(1).map(Number);
    if (octets.some((part) => !Number.isInteger(part) || part < 0 || part > 255)) return false;
    const [first, second] = octets;
    return first !== 0 && first !== 10 && first !== 127 && first !== 169
      && !(first === 172 && second >= 16 && second <= 31)
      && !(first === 192 && (second === 0 || second === 168))
      && !(first === 100 && second >= 64 && second <= 127)
      && !(first === 198 && (second === 18 || second === 19 || second === 51))
      && !(first === 203 && second === 0)
      && first < 224;
  }
  // Refuse all literal IPv6 addresses here. Provider source links use DNS
  // names, and this avoids loopback/link-local/ULA parser edge cases.
  return !host.includes(':');
}

function numberValue(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

function parseBoundedInt(value: string | null, fallback: number, min: number, max: number): number {
  const parsed = value === null ? Number.NaN : Number(value);
  return Number.isInteger(parsed) ? Math.max(min, Math.min(max, parsed)) : fallback;
}

function parsePositiveInt(value: string | undefined, fallback: number, min: number, max: number): number {
  const parsed = value === undefined ? Number.NaN : Number(value);
  return Number.isInteger(parsed) ? Math.max(min, Math.min(max, parsed)) : fallback;
}

function parseCoordinate(value: string | null, min: number, max: number): number | null {
  if (value === null || value.trim() === '') return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) && parsed >= min && parsed <= max ? parsed : Number.NaN;
}

function parseInputCoordinate(value: unknown, min: number, max: number): number | null {
  if (value === undefined || value === null || value === '') return null;
  if (typeof value !== 'number') return Number.NaN;
  return Number.isFinite(value) && value >= min && value <= max ? value : Number.NaN;
}

async function readJsonObject(request: Request, maxBytes: number, origin: string): Promise<Record<string, unknown> | Response> {
  const contentLength = Number(request.headers.get('content-length') ?? 0);
  if (Number.isFinite(contentLength) && contentLength > maxBytes) {
    return json({ error: { code: 'payload_too_large', message: 'The request body is too large' } }, 413, origin);
  }
  try {
    const parsed: unknown = JSON.parse(await readRequestText(request, maxBytes));
    if (!isRecord(parsed)) return json({ error: { code: 'invalid_body', message: 'Request body must be an object' } }, 400, origin);
    return parsed;
  } catch (error) {
    if (error instanceof RequestBodyTooLargeError) return json({ error: { code: 'payload_too_large', message: 'The request body is too large' } }, 413, origin);
    if (error instanceof RequestBodyTimeoutError) return json({ error: { code: 'request_timeout', message: 'Request body timed out' } }, 408, origin);
    if (error instanceof RequestBodyEncodingError) return json({ error: { code: 'unsupported_content_encoding', message: 'Compressed request bodies are not supported' } }, 415, origin);
    return json({ error: { code: 'invalid_json', message: 'Request body must be valid JSON' } }, 400, origin);
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isUuidValue(value: unknown): value is string {
  return typeof value === 'string' && isUuid(value);
}

function isUuid(value: string): boolean {
  return /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value);
}

type FailureSeverity = 'low' | 'medium' | 'high';

interface ClassifiedFailure {
  status: number;
  code: string;
  type: string;
  errorTag: string;
  severity: FailureSeverity;
  retryable: boolean;
  operation: string;
  message: string;
}

function classifyFailure(error: unknown, path: string): ClassifiedFailure {
  const operation = operationForPath(path);
  if (error instanceof SupabaseConfigurationError) {
    return {
      status: 503,
      code: error.code,
      type: 'configuration',
      errorTag: 'API.SERVER.CONFIGURATION',
      severity: 'high',
      retryable: false,
      operation,
      message: 'El servicio de búsqueda no está configurado. Inténtalo más tarde.',
    };
  }
  if (error instanceof SupabaseTimeoutError) {
    return {
      status: 504,
      code: error.code,
      type: 'timeout',
      errorTag: 'API.SERVER.TIMEOUT',
      severity: 'medium',
      retryable: true,
      operation,
      message: 'El servicio tardó demasiado en responder. Inténtalo de nuevo en unos segundos.',
    };
  }
  if (error instanceof SupabaseRpcError) {
    const rateLimited = error.status === 429;
    const status = rateLimited || error.status >= 500 ? 503 : 502;
    return {
      status,
      code: rateLimited ? 'upstream_rate_limited' : 'upstream_rpc_error',
      type: rateLimited ? 'rate_limit' : 'upstream',
      errorTag: rateLimited ? 'API.SERVER.RATE_LIMIT' : 'API.SERVER.UPSTREAM',
      severity: error.status >= 500 || rateLimited ? 'high' : 'medium',
      retryable: error.retryable,
      operation,
      message: rateLimited
        ? 'Hay muchas solicitudes en este momento. Inténtalo de nuevo en unos segundos.'
        : 'No pudimos completar la consulta en este momento. Inténtalo de nuevo.',
    };
  }
  if (error instanceof SupabaseResponseError) {
    return {
      status: 502,
      code: error.code,
      type: 'upstream_protocol',
      errorTag: 'API.SERVER.UPSTREAM_PROTOCOL',
      severity: 'high',
      retryable: true,
      operation,
      message: 'La fuente de datos devolvió una respuesta inválida. Inténtalo de nuevo.',
    };
  }
  if (isNetworkFailure(error)) {
    return {
      status: 503,
      code: 'upstream_connection_error',
      type: 'connection',
      errorTag: 'API.SERVER.CONNECTION',
      severity: 'medium',
      retryable: true,
      operation,
      message: 'No pudimos conectar con el servicio. Revisa tu conexión e inténtalo de nuevo.',
    };
  }
  return {
    status: 500,
    code: 'internal_error',
    type: 'internal',
    errorTag: 'API.SERVER.INTERNAL',
    severity: 'high',
    retryable: false,
    operation,
    message: 'Ocurrió un problema inesperado. Inténtalo de nuevo más tarde.',
  };
}

function isNetworkFailure(error: unknown): boolean {
  if (!error || typeof error !== 'object') return false;
  const candidate = error as { name?: unknown; message?: unknown };
  const name = typeof candidate.name === 'string' ? candidate.name : '';
  const message = typeof candidate.message === 'string' ? candidate.message : '';
  return name === 'AbortError' || /fetch|network|connect|socket|dns|timed out/i.test(`${name} ${message}`);
}

function operationForPath(path: string): string {
  if (path === '/api/v1/search' || path === '/api/v1/resolve') return 'individual_search';
  if (path === '/api/v1/resolve-batch') return 'package_search';
  if (path === '/api/v1/resolve-image') return 'recipe_ocr';
  if (path === '/api/v1/events' || path === '/api/v1/events/offer-click') return 'analytics';
  if (path === '/api/v1/feedback') return 'feedback';
  if (path === '/api/v1/tester-interest' || path === '/api/v1/android-pilot') return 'android_pilot';
  if (path.startsWith('/api/v1/admin/')) return 'admin';
  if (path.startsWith('/api/v1/provider/')) return 'provider';
  return 'api';
}

function safeErrorDetail(error: unknown): string {
  if (error instanceof SupabaseRpcError) {
    return `rpc=${error.rpcName}; upstream_status=${error.status}`;
  }
  if (error instanceof SupabaseTimeoutError) {
    return `rpc=${error.rpcName}; timeout_ms=${error.timeoutMs}`;
  }
  if (error instanceof SupabaseConfigurationError) return 'supabase_configuration';
  if (error instanceof SupabaseResponseError) return `rpc=${error.rpcName}; invalid_json=true`;
  return 'internal_error';
}

async function enforceRateLimit(request: Request, url: URL, env: Env, origin: string, requestId: string): Promise<Response | null> {
  const scope = rateLimitScope(url.pathname, request.method);
  if (!scope) return null;
  const limiter = rateLimiterForScope(scope, env);
  if (!limiter) {
    if (env.APP_ENV === 'development' || env.APP_ENV === 'test') return null;
    return errorJson(
      'rate_limit_unavailable',
      'The service is temporarily unavailable.',
      503,
      origin,
      requestId,
      'API.SERVER.RATE_LIMIT_CONFIGURATION',
      'high',
      true,
    );
  }
  try {
    const result = await limiter.limit({ key: `${scope}:${rateLimitIdentity(request)}` });
    if (result.success) return null;
    const response = errorJson(
      'rate_limited',
      'Too many requests. Try again later.',
      429,
      origin,
      requestId,
      'API.SERVER.RATE_LIMIT',
      'medium',
      true,
    );
    response.headers.set('retry-after', '60');
    return response;
  } catch {
    // In development a missing binding should not prevent local work. In
    // production, fail closed so a deployment without its abuse-control
    // binding cannot expose expensive or privileged routes without limits.
    if (env.APP_ENV !== 'development' && env.APP_ENV !== 'test') {
      return errorJson(
        'rate_limit_unavailable',
        'The service is temporarily unavailable.',
        503,
        origin,
        requestId,
        'API.SERVER.RATE_LIMIT_CONFIGURATION',
        'high',
        true,
      );
    }
    return null;
  }
}

function rateLimitScope(path: string, method: string): 'public' | 'ocr' | 'admin' | 'provider' | null {
  if (path === '/api/v1/provider-intake') return 'public';
  if (path === '/api/v1/android-pilot' && method === 'GET') return 'public';
  if (path === '/api/v1/resolve-image' && method === 'POST') return 'ocr';
  if (path === '/api/v1/search' && method === 'GET') return 'public';
  if (method === 'GET' && /^\/api\/v1\/(?:services|providers)\/[^/]+(?:\/(?:providers|services))?$/i.test(path)) return 'public';
  if ((path === '/api/v1/resolve' || path === '/api/v1/resolve-batch' || path === '/api/v1/events'
    || path === '/api/v1/events/offer-click'
    || path === '/api/v1/feedback' || path === '/api/v1/tester-interest') && method === 'POST') return 'public';
  if (path.startsWith('/api/v1/admin/')) return 'admin';
  if (path.startsWith('/api/v1/provider/')) return 'provider';
  return null;
}

function rateLimiterForScope(scope: 'public' | 'ocr' | 'admin' | 'provider', env: Env): RateLimitBinding | undefined {
  if (scope === 'ocr') return env.OCR_RATE_LIMITER;
  if (scope === 'admin') return env.ADMIN_RATE_LIMITER;
  if (scope === 'provider') return env.PROVIDER_RATE_LIMITER;
  return env.PUBLIC_RATE_LIMITER;
}

function rateLimitIdentity(request: Request): string {
  const address = request.headers.get('cf-connecting-ip')?.trim() ?? '';
  return /^[A-Fa-f0-9:.]{1,64}$/.test(address) ? address : 'unknown-client';
}

function normalizeCorsOrigin(value: string, protocol: 'http:' | 'https:' | 'any' = 'any'): string | null {
  const candidate = value.trim();
  if (!candidate || candidate === '*') return null;
  try {
    const parsed = new URL(candidate);
    if (protocol !== 'any' && parsed.protocol !== protocol) return null;
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') return null;
    // Origins never carry credentials, paths, queries or fragments. Allow a
    // single trailing slash in configuration, then normalize to URL.origin.
    if (parsed.username || parsed.password || parsed.pathname !== '/' || parsed.search || parsed.hash) return null;
    if (parsed.origin !== candidate.replace(/\/$/, '')) return null;
    return parsed.origin;
  } catch {
    return null;
  }
}

function configuredCorsOrigins(value: string | undefined): string[] {
  const candidate = value?.trim() ?? '';
  if (!candidate || candidate === '*' || candidate.length > MAX_CORS_ORIGIN_LIST_LENGTH) return [];
  const pieces = candidate.split(',');
  if (pieces.length > MAX_CORS_ORIGINS) return [];
  const origins = new Set<string>();
  for (const piece of pieces) {
    const origin = normalizeCorsOrigin(piece);
    if (origin) origins.add(origin);
  }
  return [...origins];
}

function isSecureConfiguredOrigins(value: string | undefined): boolean {
  const candidate = value?.trim() ?? '';
  if (!candidate || candidate === '*' || candidate.length > MAX_CORS_ORIGIN_LIST_LENGTH) return false;
  const pieces = candidate.split(',');
  if (pieces.length === 0 || pieces.length > MAX_CORS_ORIGINS || pieces.some((piece) => !piece.trim())) return false;
  const origins = pieces.map((piece) => normalizeCorsOrigin(piece, 'https:'));
  return origins.every((origin): origin is string => origin !== null);
}

function corsOriginForRequest(configuredOrigins: string[], requestOrigin: string | null): string {
  if (configuredOrigins.length === 0) return '*';
  if (!requestOrigin) return configuredOrigins[0];
  const normalizedRequestOrigin = normalizeCorsOrigin(requestOrigin);
  return normalizedRequestOrigin && configuredOrigins.includes(normalizedRequestOrigin)
    ? normalizedRequestOrigin
    : '';
}

function requestIdFor(request: Request): string {
  const supplied = request.headers.get('idempotency-key')?.trim()
    || request.headers.get('x-request-id')?.trim()
    || '';
  // Correlation ids are accepted only in a conservative format so logs
  // cannot be polluted with arbitrary control characters or huge values.
  if (/^[A-Za-z0-9._:-]{8,96}$/.test(supplied)) return supplied;
  return crypto.randomUUID();
}

async function scopedAdminRequestId(requestId: string, userId: string): Promise<string> {
  const input = new TextEncoder().encode(`pruevia-admin-idempotency:${userId}:${requestId}`);
  const digest = await crypto.subtle.digest('SHA-256', input);
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('');
}

function json(value: unknown, status: number, origin: string, requestId?: string): Response {
  const headers: Record<string, string> = { ...JSON_HEADERS, ...corsHeaders(origin) };
  if (requestId) headers['x-request-id'] = requestId;
  return new Response(JSON.stringify(value), { status, headers });
}

function errorJson(
  code: string,
  message: string,
  status: number,
  origin: string,
  requestId: string | undefined,
  errorTag: string,
  severity: FailureSeverity,
  retryable: boolean,
): Response {
  return json({
    error: {
      code,
      type: code.startsWith('ocr_') ? 'ocr' : 'request',
      error_tag: errorTag,
      severity,
      retryable,
      message,
      ...(requestId ? { request_id: requestId } : {}),
    },
  }, status, origin, requestId);
}

function corsHeaders(origin: string): Record<string, string> {
  return {
    ...(origin ? { 'access-control-allow-origin': origin } : {}),
    'access-control-allow-headers': 'authorization,content-type,x-request-id,idempotency-key',
    'access-control-allow-methods': 'GET,POST,PATCH,OPTIONS',
    'vary': 'Origin',
  };
}
