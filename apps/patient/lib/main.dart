import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/foundation.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';

import 'src/api_client.dart';
import 'src/local_preferences.dart';
import 'src/privacy_notice.dart';
import 'src/models.dart';
import 'src/search_guidance.dart';
import 'src/picked_file_cleanup_stub.dart'
    if (dart.library.io) 'src/picked_file_cleanup_io.dart';
import 'src/theme.dart';
import 'src/provider_portal.dart';

const bool _productFeedbackEnabled = bool.fromEnvironment(
  'PRODUCT_FEEDBACK_ENABLED',
  defaultValue: false,
);
const bool _analyticsEnabled = bool.fromEnvironment(
  'ANALYTICS_ENABLED',
  defaultValue: false,
);
const bool _providerPortalEnabled = bool.fromEnvironment(
  'PROVIDER_PORTAL_ENABLED',
  defaultValue: false,
);
const String _providerPortalHost = String.fromEnvironment(
  'PROVIDER_PORTAL_HOST',
);
// Booking is a separate product capability; source URLs cannot enable it.
const bool _patientBookingEnabled = bool.fromEnvironment(
  'PATIENT_BOOKING_ENABLED',
  defaultValue: false,
);
const String _prueviaChannel = String.fromEnvironment(
  'PRUEVIA_CHANNEL',
  defaultValue: 'public',
);
const String _appVersion = String.fromEnvironment(
  'APP_VERSION',
  defaultValue: '1.0.0+1',
);
const String _privacyPolicyUrl = String.fromEnvironment(
  'PRIVACY_POLICY_URL',
  defaultValue: 'https://pruevia.com.mx/privacidad',
);
const String _supportEmail = String.fromEnvironment(
  'SUPPORT_EMAIL',
  defaultValue: '',
);

bool shouldOpenProviderPortal(
  Uri uri, {
  required bool enabled,
  String host = '',
}) {
  if (!enabled) return false;
  if (uri.queryParameters['provider'] == '1') return true;
  final configuredHost = host.trim().toLowerCase();
  return configuredHost.isNotEmpty &&
      uri.scheme == 'https' &&
      uri.host.toLowerCase() == configuredHost;
}

Uri? privacyPolicyUri(String value) {
  final configured = value.trim();
  final uri = Uri.tryParse(
    configured.isEmpty ? 'https://pruevia.com.mx/privacidad' : configured,
  );
  if (uri == null ||
      uri.scheme != 'https' ||
      uri.host.toLowerCase() != 'pruevia.com.mx' ||
      uri.userInfo.isNotEmpty ||
      (uri.port != 0 && uri.port != 443) ||
      uri.path != '/privacidad' ||
      uri.hasQuery ||
      uri.hasFragment) {
    return null;
  }
  return uri;
}

Uri? supportMailUri(String value) {
  final email = value.trim().toLowerCase();
  if (!RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(email)) return null;
  return Uri(scheme: 'mailto', path: email);
}

Future<void> _launchTrustedContact(Uri uri) async {
  await launchUrl(uri, mode: LaunchMode.externalApplication);
}

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // A malformed remote payload must never leave patients with Flutter's red
  // debug error surface. Network/API errors are handled inline; this is the
  // last-resort UI fallback for an unexpected rendering failure.
  ErrorWidget.builder = (_) => const _AppErrorFallback();
  FlutterError.onError = (details) {
    // Release builds must not send OCR text, URLs or widget payloads to the
    // platform's default exception logger. Keep verbose diagnostics local to
    // debug development only.
    if (kDebugMode) FlutterError.dumpErrorToConsole(details);
  };
  PlatformDispatcher.instance.onError = (error, _) {
    if (kDebugMode) debugPrint('Unhandled Flutter error: $error');
    return true;
  };
  final preferences = await PatientPreferences.load();
  runApp(PatientApp(preferences: preferences));
}

class _AppErrorFallback extends StatelessWidget {
  const _AppErrorFallback();

  @override
  Widget build(BuildContext context) => Material(
    color: const Color(0xFF0B1220),
    child: Center(
      child: Card(
        margin: const EdgeInsets.all(24),
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.refresh, size: 28),
              const SizedBox(height: 12),
              Text(
                'Algo no salió como esperábamos',
                style: Theme.of(
                  context,
                ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 8),
              const Text(
                'Recarga esta pantalla para intentarlo de nuevo. Tu búsqueda no se envía ni se guarda por este error.',
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

class PatientApp extends StatefulWidget {
  const PatientApp({
    super.key,
    required this.preferences,
    this.analyticsEnabled = _analyticsEnabled,
    this.providerPortalEnabled = _providerPortalEnabled,
  });
  final PatientPreferences preferences;
  final bool analyticsEnabled;
  final bool providerPortalEnabled;
  @override
  State<PatientApp> createState() => _PatientAppState();
}

class _PatientAppState extends State<PatientApp> {
  late ThemeMode _themeMode = widget.preferences.themeMode;
  late final PatientApiClient _api = PatientApiClient(
    analyticsEnabled: widget.analyticsEnabled,
  );

  @override
  void dispose() {
    _api.close();
    super.dispose();
  }

  Future<void> _setTheme(ThemeMode mode) async {
    await widget.preferences.setThemeMode(mode);
    if (mounted) setState(() => _themeMode = mode);
  }

  Future<void> _finishOnboarding(bool consent) async {
    final effectiveConsent = widget.analyticsEnabled && consent;
    await widget.preferences.completeOnboarding(consent: effectiveConsent);
    if (effectiveConsent) {
      await _api.recordEvent(
        'consent_granted',
        consentGiven: true,
        anonymousId: widget.preferences.anonymousId,
        metadata: const {'surface': 'pwa'},
      );
    }
    if (mounted) setState(() {});
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Pruevia',
    debugShowCheckedModeBanner: false,
    scrollBehavior: const MaterialScrollBehavior().copyWith(
      dragDevices: {PointerDeviceKind.touch, PointerDeviceKind.mouse},
    ),
    theme: buildPrueviaTheme(Brightness.light),
    darkTheme: buildPrueviaTheme(Brightness.dark),
    themeMode: _themeMode,
    home:
        shouldOpenProviderPortal(
          Uri.base,
          enabled: widget.providerPortalEnabled,
          host: _providerPortalHost,
        )
        ? const ProviderPortal()
        : widget.preferences.onboardingComplete
        ? PatientShell(
            api: _api,
            preferences: widget.preferences,
            themeMode: _themeMode,
            onThemeChanged: _setTheme,
            onConsentRevoked: () async {
              await widget.preferences.revokeConsent();
              if (mounted) setState(() {});
            },
            analyticsEnabled: widget.analyticsEnabled,
            providerPortalEnabled: widget.providerPortalEnabled,
          )
        : ConsentScreen(
            preferences: widget.preferences,
            analyticsEnabled: widget.analyticsEnabled,
            onAccept: () => _finishOnboarding(true),
            onDecline: () => _finishOnboarding(false),
          ),
  );
}

class ConsentScreen extends StatelessWidget {
  const ConsentScreen({
    super.key,
    this.preferences,
    this.analyticsEnabled = false,
    required this.onAccept,
    required this.onDecline,
  });
  final PatientPreferences? preferences;
  final bool analyticsEnabled;
  final Future<void> Function() onAccept;
  final Future<void> Function() onDecline;

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 560),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const PrueviaLogo(compact: false),
                const SizedBox(height: 42),
                Text(
                  'Encuentra dónde hacer tus estudios',
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 14),
                Text(
                  'Compara estudios y sucursales con información publicada y trazable de cada proveedor.',
                  style: Theme.of(context).textTheme.bodyLarge,
                ),
                const SizedBox(height: 28),
                const _InfoCard(
                  icon: Icons.verified_outlined,
                  title: 'Información transparente',
                  text:
                      'Mostramos precio, fecha y fuente cuando están disponibles. Nunca inventamos un precio.',
                ),
                const SizedBox(height: 12),
                _InfoCard(
                  icon: Icons.lock_outline,
                  title: 'Privacidad desde el inicio',
                  text: analyticsEnabled
                      ? 'Los estudios que escribes y las imágenes que envías se procesan para ayudarte a buscar. La medición opcional usa un identificador aleatorio; consulta sus detalles en el aviso.'
                      : 'Los estudios que escribes y las imágenes que envías se procesan para ayudarte a buscar. Contamos solicitudes por día sin guardar su contenido ni identificar visitantes para esa medición. Consulta el aviso de privacidad.',
                ),
                if (privacyPolicyUri(_privacyPolicyUrl)
                    case final Uri policyUri) ...[
                  const SizedBox(height: 12),
                  if (preferences != null)
                    PrivacyNoticeReminder(
                      preferences: preferences!,
                      policyUri: policyUri,
                    ),
                  PrivacyNoticeLink(policyUri: policyUri),
                ],
                const SizedBox(height: 28),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    onPressed: analyticsEnabled ? onAccept : onDecline,
                    icon: const Icon(Icons.arrow_forward),
                    label: const Padding(
                      padding: EdgeInsets.symmetric(vertical: 4),
                      child: Text('Continuar'),
                    ),
                  ),
                ),
                if (analyticsEnabled) ...[
                  const SizedBox(height: 8),
                  SizedBox(
                    width: double.infinity,
                    child: TextButton(
                      onPressed: onDecline,
                      child: const Text('Continuar sin analítica'),
                    ),
                  ),
                ],
                const SizedBox(height: 12),
                Text(
                  'Puedes borrar tus preferencias del navegador en cualquier momento.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
            ),
          ),
        ),
      ),
    ),
  );
}

class PatientShell extends StatefulWidget {
  const PatientShell({
    super.key,
    required this.api,
    required this.preferences,
    required this.themeMode,
    required this.onThemeChanged,
    required this.onConsentRevoked,
    required this.analyticsEnabled,
    required this.providerPortalEnabled,
  });
  final PatientApiClient api;
  final PatientPreferences preferences;
  final ThemeMode themeMode;
  final Future<void> Function(ThemeMode mode) onThemeChanged;
  final Future<void> Function() onConsentRevoked;
  final bool analyticsEnabled;
  final bool providerPortalEnabled;
  @override
  State<PatientShell> createState() => _PatientShellState();
}

class _PatientShellState extends State<PatientShell> {
  int _index = 0;
  bool _feedbackPromptHandled = false;
  final _orderKey = GlobalKey<_OrderScreenState>();
  void _openOrder() => setState(() => _index = 1);

  void _selectTab(int value) {
    if (_index == 1 && value != 1) {
      _orderKey.currentState?._clearSensitiveOrderData();
    }
    setState(() => _index = value);
  }

  Future<void> _openProviderAccess() async {
    await widget.api.recordEvent(
      'provider_contact_clicked',
      consentGiven: widget.preferences.consentGiven,
      anonymousId: widget.preferences.consentGiven
          ? widget.preferences.anonymousId
          : '',
      metadata: const {'surface': 'pwa'},
    );
    if (!mounted) return;
    await Navigator.of(
      context,
    ).push(MaterialPageRoute<void>(builder: (_) => const ProviderPortal()));
  }

  Future<void> _openFeedback({
    String resultState = 'manual',
    int resultCount = 0,
    bool prompted = false,
  }) async {
    if (!_productFeedbackEnabled) return;
    if (prompted && !_feedbackPromptHandled) {
      setState(() => _feedbackPromptHandled = true);
    }
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (_) => FeedbackSheet(
        api: widget.api,
        resultState: resultState,
        resultCount: resultCount,
      ),
    );
  }

  void _dismissFeedbackPrompt() {
    if (!_feedbackPromptHandled) setState(() => _feedbackPromptHandled = true);
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      HomeScreen(
        api: widget.api,
        preferences: widget.preferences,
        onOpenOrder: _openOrder,
        onOpenProviderAccess: widget.providerPortalEnabled
            ? _openProviderAccess
            : null,
        showFeedbackInvite: _productFeedbackEnabled && !_feedbackPromptHandled,
        onFeedback: (state, count) => _openFeedback(
          resultState: state,
          resultCount: count,
          prompted: true,
        ),
        onDismissFeedback: _dismissFeedbackPrompt,
      ),
      OrderScreen(
        key: _orderKey,
        api: widget.api,
        preferences: widget.preferences,
      ),
      SettingsScreen(
        preferences: widget.preferences,
        themeMode: widget.themeMode,
        onThemeChanged: widget.onThemeChanged,
        onConsentRevoked: widget.onConsentRevoked,
        onFeedback: () => _openFeedback(),
        analyticsEnabled: widget.analyticsEnabled,
      ),
    ];
    final wide = MediaQuery.sizeOf(context).width >= 900;
    return Scaffold(
      appBar: AppBar(
        title: const PrueviaLogo(compact: true),
        actions: [
          if (privacyPolicyUri(_privacyPolicyUrl) case final Uri policyUri)
            PrivacyNoticeLink(policyUri: policyUri, compact: true),
          IconButton(
            tooltip: 'Cambiar tema',
            onPressed: () => widget.onThemeChanged(
              Theme.of(context).brightness == Brightness.dark
                  ? ThemeMode.light
                  : ThemeMode.dark,
            ),
            icon: Icon(
              Theme.of(context).brightness == Brightness.dark
                  ? Icons.light_mode_outlined
                  : Icons.dark_mode_outlined,
            ),
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: Column(
        children: [
          if (privacyPolicyUri(_privacyPolicyUrl) case final Uri policyUri)
            PrivacyNoticeReminder(
              preferences: widget.preferences,
              policyUri: policyUri,
            ),
          Expanded(
            child: Row(
              children: [
                if (wide)
                  NavigationRail(
                    selectedIndex: _index,
                    onDestinationSelected: _selectTab,
                    labelType: NavigationRailLabelType.all,
                    destinations: const [
                      NavigationRailDestination(
                        icon: Icon(Icons.search),
                        label: Text('Buscar'),
                      ),
                      NavigationRailDestination(
                        icon: Icon(Icons.description_outlined),
                        label: Text('Receta'),
                      ),
                      NavigationRailDestination(
                        icon: Icon(Icons.tune),
                        label: Text('Ajustes'),
                      ),
                    ],
                  ),
                Expanded(
                  child: IndexedStack(index: _index, children: pages),
                ),
              ],
            ),
          ),
        ],
      ),
      bottomNavigationBar: wide
          ? null
          : NavigationBar(
              selectedIndex: _index,
              onDestinationSelected: _selectTab,
              destinations: const [
                NavigationDestination(
                  icon: Icon(Icons.search),
                  label: 'Buscar',
                ),
                NavigationDestination(
                  icon: Icon(Icons.description_outlined),
                  label: 'Receta',
                ),
                NavigationDestination(icon: Icon(Icons.tune), label: 'Ajustes'),
              ],
            ),
    );
  }
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({
    super.key,
    required this.api,
    required this.preferences,
    required this.onOpenOrder,
    required this.onOpenProviderAccess,
    required this.showFeedbackInvite,
    required this.onFeedback,
    required this.onDismissFeedback,
  });
  final PatientApiClient api;
  final PatientPreferences preferences;
  final VoidCallback onOpenOrder;
  final VoidCallback? onOpenProviderAccess;
  final bool showFeedbackInvite;
  final void Function(String resultState, int resultCount) onFeedback;
  final VoidCallback onDismissFeedback;
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _query = TextEditingController();
  SearchResponse? _response;
  String? _error;
  bool _loading = false;
  int _searchRevision = 0;

  @override
  void dispose() {
    _searchRevision++;
    _query.dispose();
    super.dispose();
  }

  Future<void> _search({String? selectedServiceId}) async {
    final revision = ++_searchRevision;
    final query = _query.text.trim();
    if (query.length < 2) {
      setState(() {
        _loading = false;
        _response = null;
        _error = 'Escribe al menos dos caracteres para buscar.';
      });
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
      _response = null;
    });
    try {
      final response = await widget.api.search(
        query,
        selectedServiceId: selectedServiceId,
      );
      if (!_isCurrentSearch(revision)) return;
      if (selectedServiceId != null &&
          (response.services.isEmpty ||
              response.services.any(
                (service) =>
                    service.id != selectedServiceId ||
                    service.resolutionStatus != 'resolved' ||
                    service.selectionMethod != 'user_confirmed',
              ))) {
        throw const PatientApiException(
          409,
          'selection_not_confirmed',
          'No pudimos consultar el estudio seleccionado. Vuelve a buscar y confirma la opción que coincide con tu orden.',
        );
      }
      setState(() => _response = response);
      await widget.api.recordEvent(
        'search_completed',
        consentGiven: widget.preferences.consentGiven,
        anonymousId: widget.preferences.consentGiven
            ? widget.preferences.anonymousId
            : '',
        metadata: {'result_count': response.services.length},
      );
    } on PatientApiException catch (error) {
      if (_isCurrentSearch(revision)) {
        setState(() => _error = error.message);
      }
    } catch (_) {
      if (_isCurrentSearch(revision)) {
        setState(
          () => _error =
              'No pudimos conectar con Pruevia. Revisa tu conexión e inténtalo de nuevo.',
        );
      }
    } finally {
      if (_isCurrentSearch(revision)) setState(() => _loading = false);
    }
  }

  bool _isCurrentSearch(int revision) => mounted && revision == _searchRevision;

  void _onQueryChanged(String _) {
    _searchRevision++;
    setState(() {
      _loading = false;
      _error = null;
      _response = null;
    });
  }

  Future<void> _selectStudy(SearchSuggestion candidate) async {
    if (_loading || _response == null) return;
    final revision = _searchRevision;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Confirma el estudio de tu orden'),
        content: Text(
          'Buscaste: ${_response!.query}.\n\n'
          'Seleccionaste: ${candidate.displayName}.\n\n'
          'Comprueba que el nombre y sus detalles coincidan con tu orden. '
          'Consultar sus opciones no confirma otros estudios ni la cobertura de tu receta completa.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Volver'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Confirmar y consultar opciones'),
          ),
        ],
      ),
    );
    if (confirmed != true || !_isCurrentSearch(revision)) return;
    await _search(selectedServiceId: candidate.itemId);
  }

  @override
  Widget build(BuildContext context) {
    final pinnedResults =
        kIsWeb &&
        MediaQuery.sizeOf(context).width >= 900 &&
        !_loading &&
        _response != null &&
        _response!.services.isNotEmpty;
    if (!pinnedResults) {
      return _PageFrame(
        child: _buildContent(
          context,
          includeExplorer: true,
          includeFeedback: true,
        ),
      );
    }
    return _PageFrame.slivers(
      slivers: [
        SliverToBoxAdapter(
          child: _buildContent(
            context,
            includeExplorer: false,
            includeFeedback: false,
          ),
        ),
        SearchResultsSliverExplorer(
          services: _response!.services,
          currentQuery: _response!.query,
          api: widget.api,
          preferences: widget.preferences,
          onSearch: _searchStudy,
          onSelect: _selectStudy,
        ),
        if (widget.showFeedbackInvite)
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.only(top: 16),
              child: _feedbackInvitation(),
            ),
          ),
      ],
    );
  }

  Widget _buildContent(
    BuildContext context, {
    required bool includeExplorer,
    required bool includeFeedback,
  }) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      const _Eyebrow('BÚSQUEDA DE ESTUDIOS'),
      Text(
        'Compara antes de ir',
        style: Theme.of(
          context,
        ).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w800),
      ),
      const SizedBox(height: 10),
      Text(
        'Escribe el estudio tal como aparece en tu orden. Mostraremos coincidencias, condiciones del proveedor y sucursales para consultar.',
        style: Theme.of(context).textTheme.bodyLarge,
      ),
      const SizedBox(height: 6),
      if (widget.onOpenProviderAccess != null) ...[
        Align(
          alignment: Alignment.centerRight,
          child: TextButton.icon(
            onPressed: widget.onOpenProviderAccess,
            icon: const Icon(Icons.business_center_outlined, size: 18),
            label: const Text('Acceso para proveedores'),
          ),
        ),
      ],
      const SizedBox(height: 24),
      LayoutBuilder(
        builder: (context, constraints) {
          final stacked = constraints.maxWidth < 560;
          final field = TextField(
            controller: _query,
            inputFormatters: [LengthLimitingTextInputFormatter(200)],
            textInputAction: TextInputAction.search,
            onChanged: _onQueryChanged,
            onSubmitted: (_) => _search(),
            decoration: const InputDecoration(
              labelText: '¿Qué estudio necesitas?',
              hintText: 'Ej. biometría hemática',
              prefixIcon: Icon(Icons.search),
            ),
          );
          final button = FilledButton(
            onPressed: _loading ? null : _search,
            child: Padding(
              padding: const EdgeInsets.symmetric(vertical: 15),
              child: Text(_loading ? 'Buscando…' : 'Buscar'),
            ),
          );
          return stacked
              ? Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [field, const SizedBox(height: 10), button],
                )
              : Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(child: field),
                    const SizedBox(width: 10),
                    button,
                  ],
                );
        },
      ),
      const SizedBox(height: 14),
      _ResponsiveActions(
        children: [
          OutlinedButton.icon(
            onPressed: widget.onOpenOrder,
            icon: const Icon(Icons.document_scanner_outlined),
            label: const Text('Tengo una receta con varios estudios'),
          ),
        ],
      ),
      if (_error != null) ...[
        const SizedBox(height: 18),
        _ErrorBanner(message: _error!),
      ],
      if (_loading)
        const Padding(
          padding: EdgeInsets.only(top: 32),
          child: Center(child: CircularProgressIndicator()),
        ),
      if (!_loading && _response != null) ...[
        const SizedBox(height: 30),
        if (_response!.notice != null) ...[
          _InfoCard(
            icon: Icons.info_outline,
            title: 'Sobre tu búsqueda',
            text: _response!.notice!,
          ),
          const SizedBox(height: 14),
        ],
        if (_response!.services.any(
          (service) => service.selectionMethod == 'user_confirmed',
        )) ...[
          _InfoCard(
            icon: Icons.check_circle_outline,
            title: 'Elegiste este estudio',
            text:
                '${_response!.services.first.displayName}. Las opciones corresponden sólo a tu selección; no confirman otros estudios ni la cobertura de tu receta completa.',
          ),
          const SizedBox(height: 14),
        ],
        if (_response!.guidance == null)
          _ResultHeader(
            query:
                _response!.services.any(
                  (service) => service.selectionMethod == 'user_confirmed',
                )
                ? _response!.services.first.displayName
                : _response!.query,
            services: _response!.services,
          ),
        const SizedBox(height: 14),
        if (_response!.guidance != null)
          _SpecimenSearchGuidanceCard(
            guidance: _response!.guidance!,
            onSearch: (name) {
              _query.text = name;
              _search();
            },
          ),
        if (_response!.guidance == null && _response!.services.isEmpty) ...[
          if (_response!.notice == null)
            _EmptyState(
              title: 'No encontramos una coincidencia segura',
              text: noMatchGuidance(_response!.query),
            ),
          if (_response!.suggestions.isNotEmpty) ...[
            const SizedBox(height: 12),
            Text(
              'Opciones posibles para buscar (confirma con tu orden):',
              style: Theme.of(context).textTheme.titleSmall,
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: _response!.suggestions
                  .map(
                    (suggestion) => ActionChip(
                      label: Text(suggestion.displayName),
                      onPressed: () => _selectStudy(suggestion),
                    ),
                  )
                  .toList(growable: false),
            ),
          ],
        ],
        if (includeExplorer &&
            _response!.guidance == null &&
            _response!.services.isNotEmpty)
          SearchResultsExplorer(
            services: _response!.services,
            currentQuery: _response!.query,
            api: widget.api,
            preferences: widget.preferences,
            onSearch: _searchStudy,
            onSelect: _selectStudy,
          ),
        if (includeFeedback && widget.showFeedbackInvite) ...[
          const SizedBox(height: 16),
          _feedbackInvitation(),
        ],
      ],
      if (_response == null && !_loading)
        const Padding(
          padding: EdgeInsets.only(top: 38),
          child: _InfoCard(
            icon: Icons.fact_check_outlined,
            title: 'Resultados trazables',
            text:
                'Los precios se muestran con su fuente y fecha. Si un proveedor no publica precio, lo indicaremos como “Cotizar”.',
          ),
        ),
    ],
  );

  void _searchStudy(String name) {
    _query.text = name;
    _search();
  }

  Widget _feedbackInvitation() => _FeedbackInvitation(
    onSend: () => widget.onFeedback(
      _response!.services.isEmpty
          ? 'no_match'
          : _response!.services.any(
              (service) => service.resolutionStatus == 'ambiguous',
            )
          ? 'ambiguous'
          : 'results',
      _response!.services.length,
    ),
    onDismiss: widget.onDismissFeedback,
  );
}

/// Keeps the provider entry visible without turning the public patient flow
/// into a role-selection or registration wall. Authentication is handled by
/// the provider identity flow; this sheet intentionally never collects
/// credentials or clinical data.
class ProviderAccessSheet extends StatelessWidget {
  const ProviderAccessSheet({super.key});

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(24, 4, 24, 28),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 560),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  Icons.business_center_outlined,
                  color: colors.primary,
                  size: 32,
                ),
                const SizedBox(height: 12),
                Text(
                  'Acceso para proveedores',
                  style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 8),
                const Text(
                  'Administra un perfil de empresa o sucursal que ya esté en Pruevia. La búsqueda de pacientes no requiere cuenta.',
                ),
                const SizedBox(height: 18),
                const _ProviderSecurityNote(
                  icon: Icons.verified_user_outlined,
                  title: 'Cuenta y alcance verificados',
                  text:
                      'Solo podrás editar las empresas y sucursales que estén aprobadas para tu cuenta.',
                ),
                const SizedBox(height: 10),
                const _ProviderSecurityNote(
                  icon: Icons.phonelink_lock_outlined,
                  title: 'Segundo factor',
                  text:
                      'Las acciones sensibles requieren un código temporal de una aplicación autenticadora.',
                ),
                const SizedBox(height: 22),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    onPressed: () => Navigator.of(context).pop(),
                    icon: const Icon(Icons.lock_outline),
                    label: const Text('Continuar al acceso seguro'),
                  ),
                ),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: TextButton(
                    onPressed: () => Navigator.of(context).pop(),
                    child: const Text('Cerrar'),
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  'Si aún no tienes un perfil, el reclamo se inicia después de autenticarte y siempre requiere revisión.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _ProviderSecurityNote extends StatelessWidget {
  const _ProviderSecurityNote({
    required this.icon,
    required this.title,
    required this.text,
  });

  final IconData icon;
  final String title;
  final String text;

  @override
  Widget build(BuildContext context) => Card(
    margin: EdgeInsets.zero,
    child: ListTile(
      leading: Icon(icon),
      title: Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
      subtitle: Text(text),
    ),
  );
}

class OrderScreen extends StatefulWidget {
  const OrderScreen({super.key, required this.api, required this.preferences});
  final PatientApiClient api;
  final PatientPreferences preferences;
  @override
  State<OrderScreen> createState() => _OrderScreenState();
}

class _OrderScreenState extends State<OrderScreen> with WidgetsBindingObserver {
  static const _maxImageBytes = 5 * 1024 * 1024;
  final _text = TextEditingController();
  final _picker = ImagePicker();
  PackageObjective _objective = PackageObjective.allInOne;
  PackageResponse? _response;
  Uint8List? _selectedImage;
  String? _mimeType;
  String? _error;
  bool _loading = false;
  // Invalidate in-flight work whenever medical state is erased or the app is
  // backgrounded, so a late network response cannot repopulate the UI.
  int _sensitiveGeneration = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    // image_picker can leave a capture in its temporary cache if Android
    // kills the activity while the picker is open. Recovering the lost handle
    // and deleting it immediately prevents a later restart from retaining a
    // medical image outside the in-memory order state.
    if (!kIsWeb) unawaited(_discardLostPickerData());
  }

  Future<void> _discardLostPickerData() async {
    try {
      final lost = await _picker.retrieveLostData();
      for (final file in lost.files ?? const <XFile>[]) {
        await deletePickedFile(file.path);
      }
    } catch (_) {
      // A missing plugin or an already-collected cache file is harmless.
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.inactive ||
        state == AppLifecycleState.paused) {
      _clearSensitiveOrderData();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _sensitiveGeneration += 1;
    _selectedImage = null;
    _response = null;
    _text.dispose();
    super.dispose();
  }

  void _clearSensitiveOrderData() {
    _sensitiveGeneration += 1;
    if (!mounted) return;
    setState(() {
      _selectedImage = null;
      _mimeType = null;
      _response = null;
      _text.clear();
      _error = null;
      _loading = false;
    });
  }

  Future<void> _resolveText() async {
    if (_text.text.trim().isEmpty) {
      setState(() => _error = 'Pega o escribe al menos un estudio.');
      return;
    }
    final generation = _sensitiveGeneration;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final response = await widget.api.resolvePackage(
        text: _text.text,
        objective: _objective,
      );
      if (!mounted || generation != _sensitiveGeneration) return;
      setState(() => _response = response);
      if (!mounted || generation != _sensitiveGeneration) return;
      await widget.api.recordEvent(
        'package_resolved',
        consentGiven: widget.preferences.consentGiven,
        anonymousId: widget.preferences.consentGiven
            ? widget.preferences.anonymousId
            : '',
        metadata: {
          'item_count': response.items.length,
          'status': response.packageStatus,
        },
      );
    } on PatientApiException catch (error) {
      if (mounted && generation == _sensitiveGeneration) {
        setState(() => _error = error.message);
      }
    } catch (_) {
      if (mounted && generation == _sensitiveGeneration) {
        setState(
          () => _error =
              'No pudimos resolver la receta. Revisa tu conexión e inténtalo de nuevo.',
        );
      }
    } finally {
      if (mounted && generation == _sensitiveGeneration) {
        setState(() => _loading = false);
      }
    }
  }

  Future<void> _pickImage(ImageSource source) async {
    final generation = _sensitiveGeneration;
    try {
      final file = await _picker.pickImage(
        source: source,
        imageQuality: 90,
        maxWidth: 2500,
        maxHeight: 2500,
      );
      if (file == null) return;
      // Stream the picked file with a hard cap instead of loading an
      // untrusted local file completely before checking its size.
      final builder = BytesBuilder(copy: false);
      var totalBytes = 0;
      try {
        await for (final chunk in file.openRead()) {
          totalBytes += chunk.length;
          if (totalBytes > _maxImageBytes) break;
          builder.add(chunk);
        }
      } finally {
        await deletePickedFile(file.path);
      }
      if (totalBytes > _maxImageBytes) {
        if (!mounted || generation != _sensitiveGeneration) return;
        setState(
          () => _error =
              'La imagen supera el límite de 5 MiB. Elige una foto más ligera.',
        );
        return;
      }
      if (!mounted || generation != _sensitiveGeneration) return;
      final bytes = builder.takeBytes();
      final mime = _mimeFor(file.name);
      setState(() {
        _selectedImage = bytes;
        _mimeType = mime;
        _error = null;
        _response = null;
        _loading = true;
      });
      final response = await widget.api.resolveImage(
        bytes,
        mime,
        objective: _objective,
      );
      if (!mounted || generation != _sensitiveGeneration) return;
      setState(() {
        _response = response;
        // Do not retain the original medical image after OCR has completed.
        _selectedImage = null;
        _mimeType = null;
        if (response.ocr != null) _text.text = response.ocr!.text;
      });
      if (!mounted || generation != _sensitiveGeneration) return;
      await widget.api.recordEvent(
        'package_resolved_from_image',
        consentGiven: widget.preferences.consentGiven,
        anonymousId: widget.preferences.consentGiven
            ? widget.preferences.anonymousId
            : '',
        metadata: {
          'item_count': response.items.length,
          'review_required': response.ocr?.reviewRequired ?? false,
        },
      );
    } on PatientApiException catch (error) {
      if (mounted && generation == _sensitiveGeneration) {
        setState(() => _error = error.message);
      }
    } catch (_) {
      if (mounted && generation == _sensitiveGeneration) {
        setState(
          () => _error =
              'No pudimos leer esa imagen. Puedes escribir los estudios manualmente.',
        );
      }
    } finally {
      if (mounted && generation == _sensitiveGeneration) {
        setState(() {
          _selectedImage = null;
          _mimeType = null;
          _loading = false;
        });
      }
    }
  }

  String _mimeFor(String name) {
    final lower = name.toLowerCase();
    if (lower.endsWith('.png')) return 'image/png';
    if (lower.endsWith('.webp')) return 'image/webp';
    return 'image/jpeg';
  }

  @override
  Widget build(BuildContext context) => _PageFrame(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const _Eyebrow('RECETA / VARIOS ESTUDIOS'),
        Text(
          'Resuelve tu orden completa',
          style: Theme.of(
            context,
          ).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 10),
        Text(
          'Cada renglón se revisa por separado. Si algo es ambiguo, te lo pediremos confirmar antes de mostrar opciones.',
          style: Theme.of(context).textTheme.bodyLarge,
        ),
        const SizedBox(height: 22),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                TextField(
                  controller: _text,
                  inputFormatters: [LengthLimitingTextInputFormatter(4000)],
                  minLines: 5,
                  maxLines: 10,
                  textCapitalization: TextCapitalization.sentences,
                  decoration: const InputDecoration(
                    labelText: 'Escribe o pega los estudios',
                    hintText:
                        '1. B H\n2. Q S completa\n3. EGO\n4. Perfil tiroideo',
                  ),
                ),
                const SizedBox(height: 16),
                DropdownButtonFormField<PackageObjective>(
                  initialValue: _objective,
                  decoration: const InputDecoration(
                    labelText: 'Cómo quieres comparar',
                  ),
                  items: PackageObjective.values
                      .map(
                        (item) => DropdownMenuItem(
                          value: item,
                          child: Text(item.label),
                        ),
                      )
                      .toList(),
                  onChanged: _loading
                      ? null
                      : (value) {
                          if (value != null) setState(() => _objective = value);
                        },
                ),
                if (_selectedImage != null) ...[
                  const SizedBox(height: 12),
                  Text(
                    'Imagen lista para OCR (${_mimeType ?? 'imagen'})',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
                _ResponsiveActions(
                  children: [
                    TextButton.icon(
                      onPressed: _loading ? null : _clearSensitiveOrderData,
                      icon: const Icon(Icons.delete_outline),
                      label: const Text('Borrar datos de esta orden'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 14),
        _ResponsiveActions(
          children: [
            FilledButton.icon(
              onPressed: _loading ? null : _resolveText,
              icon: const Icon(Icons.search),
              label: const Text('Resolver estudios'),
            ),
            OutlinedButton.icon(
              onPressed: _loading
                  ? null
                  : () => _pickImage(
                      kIsWeb ? ImageSource.gallery : ImageSource.camera,
                    ),
              icon: Icon(
                kIsWeb ? Icons.upload_file : Icons.photo_camera_outlined,
              ),
              label: Text(kIsWeb ? 'Subir receta' : 'Tomar foto'),
            ),
            if (!kIsWeb)
              OutlinedButton.icon(
                onPressed: _loading
                    ? null
                    : () => _pickImage(ImageSource.gallery),
                icon: const Icon(Icons.photo_library_outlined),
                label: const Text('Galería'),
              ),
          ],
        ),
        if (_error != null) ...[
          const SizedBox(height: 18),
          _ErrorBanner(message: _error!),
        ],
        if (_loading)
          const Padding(
            padding: EdgeInsets.only(top: 28),
            child: Center(child: CircularProgressIndicator()),
          ),
        if (_response?.ocr != null) ...[
          const SizedBox(height: 22),
          OcrReviewCard(
            response: _response!,
            controller: _text,
            onResolve: _resolveText,
          ),
        ],
        if (_response != null) ...[
          const SizedBox(height: 22),
          PackageResultView(response: _response!),
        ],
      ],
    ),
  );
}

class OcrReviewCard extends StatelessWidget {
  const OcrReviewCard({
    super.key,
    required this.response,
    required this.controller,
    required this.onResolve,
  });
  final PackageResponse response;
  final TextEditingController controller;
  final VoidCallback onResolve;
  @override
  Widget build(BuildContext context) {
    final review = response.ocr!.reviewRequired;
    return Card(
      color: review
          ? Theme.of(context).colorScheme.tertiaryContainer
          : Theme.of(context).colorScheme.secondaryContainer,
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  review
                      ? Icons.warning_amber_rounded
                      : Icons.check_circle_outline,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    review
                        ? 'Revisa la transcripción antes de continuar'
                        : 'Transcripción lista para revisar',
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text(
              'El texto se puede editar. Pruevia no corrige ni inventa palabras automáticamente.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 12),
            TextField(
              controller: controller,
              inputFormatters: [LengthLimitingTextInputFormatter(4000)],
              minLines: 2,
              maxLines: 8,
              decoration: const InputDecoration(labelText: 'Texto reconocido'),
            ),
            if (response.ocr!.lowConfidenceLines.isNotEmpty) ...[
              const SizedBox(height: 10),
              Text(
                'Líneas para verificar: ${response.ocr!.lowConfidenceLines.join(' · ')}',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
            const SizedBox(height: 12),
            _ResponsiveActions(
              children: [
                FilledButton.icon(
                  onPressed: onResolve,
                  icon: const Icon(Icons.refresh),
                  label: const Text('Resolver texto corregido'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class PackageResultView extends StatelessWidget {
  const PackageResultView({super.key, required this.response});
  final PackageResponse response;
  @override
  Widget build(BuildContext context) {
    final tone = response.packageStatus == 'ready'
        ? Theme.of(context).colorScheme.primaryContainer
        : Theme.of(context).colorScheme.tertiaryContainer;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Card(
          color: tone,
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Row(
              children: [
                Icon(
                  response.packageStatus == 'ready'
                      ? Icons.check_circle_outline
                      : Icons.info_outline,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    _packageMessage(response),
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 14),
        ...response.items.map(
          (item) => Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              leading: CircleAvatar(child: Text('${item.index}')),
              title: Text(item.input),
              subtitle: Text(_itemMessage(item)),
              trailing: _StatusChip(status: item.status),
            ),
          ),
        ),
        if (response.solutions.isNotEmpty) ...[
          const SizedBox(height: 12),
          Text(
            'Opciones de cobertura',
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 10),
          ...response.solutions.asMap().entries.map(
            (entry) => SolutionCard(
              solution: entry.value,
              recommended: entry.key == 0,
            ),
          ),
        ],
        if (response.solutions.isEmpty && response.items.isNotEmpty)
          const _EmptyState(
            title: 'Aún no hay una combinación confirmada',
            text:
                'Confirma los estudios ambiguos o revisa los renglones sin coincidencia segura.',
          ),
      ],
    );
  }

  String _packageMessage(
    PackageResponse value,
  ) => switch (value.packageStatus) {
    'ready' => 'Encontramos una opción completa para tu orden.',
    'partial' =>
      'Encontramos parte de tu orden; algunos estudios faltan o requieren cotización.',
    'needs_clarification' =>
      'Necesitamos confirmar uno o más estudios antes de comparar sucursales.',
    _ => 'No encontramos coincidencias seguras para esta orden.',
  };
  String _itemMessage(PackageItem item) {
    final preparation =
        item.preparationNote == null || item.preparationNote!.isEmpty
        ? null
        : 'Indicación de la orden: ${item.preparationNote}';
    if (item.status == 'resolved') {
      final match = item.candidates.isNotEmpty
          ? 'Coincide con ${item.candidates.first.displayName}'
          : 'Coincidencia confirmada';
      return preparation == null ? match : '$match · $preparation';
    }
    if (item.candidates.isNotEmpty) {
      final matches =
          'Posibles coincidencias: ${item.candidates.map((candidate) => candidate.displayName).join(', ')}';
      return preparation == null ? matches : '$matches · $preparation';
    }
    return preparation == null
        ? 'Necesita revisión manual'
        : 'Necesita revisión manual · $preparation';
  }
}

class SolutionCard extends StatelessWidget {
  const SolutionCard({
    super.key,
    required this.solution,
    required this.recommended,
  });
  final PackageSolution solution;
  final bool recommended;
  @override
  Widget build(BuildContext context) {
    final price = solution.totalAmountMinor == null
        ? 'Precio a cotizar'
        : '${_money(solution.totalAmountMinor!, solution.currency ?? 'MXN')} total';
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    recommended ? 'Mejor coincidencia' : 'Alternativa',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                if (recommended) const _StatusChip(status: 'recomendado'),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              '${solution.coveragePercent.toStringAsFixed(0)}% cubierto · ${solution.locationCount} sucursal${solution.locationCount == 1 ? '' : 'es'} · $price',
            ),
            if (solution.requiresQuote) ...[
              const SizedBox(height: 8),
              Text(
                'Algún precio no está publicado; confirma directamente con el proveedor.',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
            const SizedBox(height: 12),
            ...solution.locations.map(
              (location) => ListTile(
                contentPadding: EdgeInsets.zero,
                leading: const Icon(Icons.location_on_outlined),
                title: Text(location.name),
                subtitle: Text(
                  location.providerName +
                      (location.distanceMeters == null
                          ? ''
                          : ' · ${_distance(location.distanceMeters!)}') +
                      '\n${location.address ?? 'Dirección no disponible'}',
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Explores individual-search results by provider first. A long list of
/// service cards hides which branches belong to the same business; this view
/// keeps the evidence grouped and uses a two-column layout on wide screens,
/// with collapsible providers/branches on phones.
class _SpecimenSearchGuidanceCard extends StatelessWidget {
  const _SpecimenSearchGuidanceCard({
    required this.guidance,
    required this.onSearch,
  });

  final SearchGuidance guidance;
  final ValueChanged<String> onSearch;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(guidance.title, style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 8),
          Text(guidance.message),
          const SizedBox(height: 12),
          for (final option in guidance.options)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: ListTile(
                contentPadding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 4,
                ),
                shape: RoundedRectangleBorder(
                  side: BorderSide(
                    color: Theme.of(context).colorScheme.outlineVariant,
                  ),
                  borderRadius: BorderRadius.circular(12),
                ),
                title: Text(option.displayName),
                subtitle: Text(option.detail),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => onSearch(option.displayName),
              ),
            ),
          if (guidance.options.isEmpty)
            const Text(
              'No hay opciones verificadas para mostrar en este momento. Escribe el nombre completo de tu orden.',
            ),
          const SizedBox(height: 4),
          const Text(
            'Los estudios tienen propósitos y muestras distintos. No se ha seleccionado ninguno por ti.',
          ),
        ],
      ),
    ),
  );
}

class SearchResultsExplorer extends StatefulWidget {
  const SearchResultsExplorer({
    super.key,
    required this.services,
    this.currentQuery = '',
    this.api,
    this.preferences,
    this.onSearch,
    this.onSelect,
  });
  final List<SearchService> services;
  final String currentQuery;
  final PatientApiClient? api;
  final PatientPreferences? preferences;
  final ValueChanged<String>? onSearch;
  final ValueChanged<SearchSuggestion>? onSelect;

  @override
  State<SearchResultsExplorer> createState() => _SearchResultsExplorerState();
}

class _SearchResultsExplorerState extends State<SearchResultsExplorer> {
  String? _selectedProvider;

  @override
  Widget build(BuildContext context) {
    final groups = _providerGroups(widget.services);
    final studyNumbers = _studyNumbers(widget.services);
    final selectedKey = groups.any((group) => group.key == _selectedProvider)
        ? _selectedProvider!
        : groups.firstOrNull?.key;
    final selected = groups
        .where((group) => group.key == selectedKey)
        .firstOrNull;
    final unmatched = widget.services
        .where(
          (service) =>
              service.offers.isEmpty &&
              service.resolutionStatus != 'ambiguous' &&
              service.resolutionStatus != 'no_match',
        )
        .toList(growable: false);
    final ambiguous = widget.services
        .where(
          (service) =>
              service.resolutionStatus == 'ambiguous' ||
              service.resolutionStatus == 'no_match',
        )
        .length;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _SearchInterpretation(
          serviceCount: widget.services.length,
          providerCount: groups.length,
          ambiguousCount: ambiguous,
          selectedByUser: widget.services.any(
            (service) => service.selectionMethod == 'user_confirmed',
          ),
        ),
        if (ambiguous > 0 &&
            (widget.onSelect != null || widget.onSearch != null)) ...[
          const SizedBox(height: 14),
          _StudyChoices(
            services: widget.services,
            onSelect:
                widget.onSelect ??
                (candidate) => widget.onSearch!(candidate.displayName),
          ),
        ],
        if (widget.services.isNotEmpty) ...[
          const SizedBox(height: 14),
          _ServiceSummaries(
            services: widget.services,
            studyNumbers: studyNumbers,
          ),
        ],
        if (groups.isNotEmpty) ...[
          const SizedBox(height: 14),
          LayoutBuilder(
            builder: (context, constraints) {
              final wide = constraints.maxWidth >= 820;
              if (!wide) {
                return Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    _ProviderPicker(
                      groups: groups,
                      selectedKey: selectedKey,
                      onSelected: (key) {
                        final group = groups.firstWhere(
                          (group) => group.key == key,
                        );
                        _selectProvider(key);
                        Navigator.of(context).push<void>(
                          MaterialPageRoute(
                            builder: (_) => _ProviderMatchesScreen(
                              group: group,
                              studyNumbers: studyNumbers,
                              api: widget.api,
                              preferences: widget.preferences,
                            ),
                          ),
                        );
                      },
                    ),
                  ],
                );
              }
              return Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SizedBox(
                    width: 270,
                    child: _ProviderPicker(
                      groups: groups,
                      selectedKey: selectedKey,
                      onSelected: _selectProvider,
                    ),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: selected == null
                        ? const _EmptyState(
                            title: 'Selecciona un proveedor',
                            text:
                                'Elige una empresa para ver sus sucursales, precios y fuentes.',
                          )
                        : _ProviderDetails(
                            group: selected,
                            studyNumbers: studyNumbers,
                            api: widget.api,
                            preferences: widget.preferences,
                          ),
                  ),
                ],
              );
            },
          ),
        ],
        if (unmatched.isNotEmpty) ...[
          const SizedBox(height: 16),
          _UnmatchedServices(services: unmatched),
        ],
      ],
    );
  }

  void _selectProvider(String key) => setState(() => _selectedProvider = key);
}

/// Wide-screen counterpart that uses a pinned sliver for the provider picker.
/// The pinned header is bounded by the result group, so it releases once the
/// final branch has scrolled past instead of covering later page content.
class SearchResultsSliverExplorer extends StatefulWidget {
  const SearchResultsSliverExplorer({
    super.key,
    required this.services,
    this.currentQuery = '',
    this.api,
    this.preferences,
    this.onSearch,
    this.onSelect,
  });

  final List<SearchService> services;
  final String currentQuery;
  final PatientApiClient? api;
  final PatientPreferences? preferences;
  final ValueChanged<String>? onSearch;
  final ValueChanged<SearchSuggestion>? onSelect;

  @override
  State<SearchResultsSliverExplorer> createState() =>
      _SearchResultsSliverExplorerState();
}

class _SearchResultsSliverExplorerState
    extends State<SearchResultsSliverExplorer> {
  String? _selectedProvider;

  @override
  Widget build(BuildContext context) {
    final groups = _providerGroups(widget.services);
    final studyNumbers = _studyNumbers(widget.services);
    final selectedKey = groups.any((group) => group.key == _selectedProvider)
        ? _selectedProvider!
        : groups.firstOrNull?.key;
    final selected = groups
        .where((group) => group.key == selectedKey)
        .firstOrNull;
    final unmatched = widget.services
        .where(
          (service) =>
              service.offers.isEmpty &&
              service.resolutionStatus != 'ambiguous' &&
              service.resolutionStatus != 'no_match',
        )
        .toList(growable: false);
    final ambiguous = widget.services
        .where(
          (service) =>
              service.resolutionStatus == 'ambiguous' ||
              service.resolutionStatus == 'no_match',
        )
        .length;
    final viewportHeight = MediaQuery.sizeOf(context).height;
    final desiredPickerHeight = 62.0 + groups.length * 82.0;
    final pickerExtent = desiredPickerHeight
        .clamp(180.0, (viewportHeight - 112).clamp(240.0, 680.0))
        .toDouble();

    return SliverMainAxisGroup(
      slivers: [
        SliverToBoxAdapter(
          child: Padding(
            padding: const EdgeInsets.only(top: 14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _SearchInterpretation(
                  serviceCount: widget.services.length,
                  providerCount: groups.length,
                  ambiguousCount: ambiguous,
                  selectedByUser: widget.services.any(
                    (service) => service.selectionMethod == 'user_confirmed',
                  ),
                ),
                if (ambiguous > 0 &&
                    (widget.onSelect != null || widget.onSearch != null)) ...[
                  const SizedBox(height: 14),
                  _StudyChoices(
                    services: widget.services,
                    onSelect:
                        widget.onSelect ??
                        (candidate) => widget.onSearch!(candidate.displayName),
                  ),
                ],
                const SizedBox(height: 14),
                _ServiceSummaries(
                  services: widget.services,
                  studyNumbers: studyNumbers,
                ),
                if (groups.isNotEmpty) const SizedBox(height: 14),
              ],
            ),
          ),
        ),
        if (groups.isNotEmpty && selected != null)
          SliverCrossAxisGroup(
            slivers: [
              SliverCrossAxisExpanded(
                flex: 1,
                sliver: SliverMainAxisGroup(
                  slivers: [
                    SliverPersistentHeader(
                      pinned: true,
                      delegate: _PinnedProviderPickerDelegate(
                        extent: pickerExtent,
                        cacheKey:
                            '${groups.map((group) => group.key).join('|')}:$selectedKey',
                        child: _ProviderPicker(
                          groups: groups,
                          selectedKey: selectedKey,
                          scrollable: true,
                          onSelected: (key) =>
                              setState(() => _selectedProvider = key),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              SliverCrossAxisExpanded(
                flex: 3,
                sliver: SliverToBoxAdapter(
                  child: Padding(
                    padding: const EdgeInsets.only(left: 16),
                    child: _ProviderDetails(
                      group: selected,
                      studyNumbers: studyNumbers,
                      api: widget.api,
                      preferences: widget.preferences,
                    ),
                  ),
                ),
              ),
            ],
          ),
        if (unmatched.isNotEmpty)
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.only(top: 16),
              child: _UnmatchedServices(services: unmatched),
            ),
          ),
      ],
    );
  }
}

class _PinnedProviderPickerDelegate extends SliverPersistentHeaderDelegate {
  const _PinnedProviderPickerDelegate({
    required this.extent,
    required this.cacheKey,
    required this.child,
  });

  final double extent;
  final String cacheKey;
  final Widget child;

  @override
  double get minExtent => extent;

  @override
  double get maxExtent => extent;

  @override
  Widget build(
    BuildContext context,
    double shrinkOffset,
    bool overlapsContent,
  ) => ColoredBox(
    color: Theme.of(context).scaffoldBackgroundColor,
    child: Padding(
      padding: const EdgeInsets.only(right: 8, bottom: 8),
      child: child,
    ),
  );

  @override
  bool shouldRebuild(covariant _PinnedProviderPickerDelegate oldDelegate) =>
      oldDelegate.extent != extent || oldDelegate.cacheKey != cacheKey;
}

class _SearchInterpretation extends StatelessWidget {
  const _SearchInterpretation({
    required this.serviceCount,
    required this.providerCount,
    required this.ambiguousCount,
    this.selectedByUser = false,
  });

  final int serviceCount;
  final int providerCount;
  final int ambiguousCount;
  final bool selectedByUser;

  @override
  Widget build(BuildContext context) {
    final text = selectedByUser
        ? providerCount == 0
              ? 'Para el estudio que elegiste no hay una oferta vigente para mostrar.'
              : 'Para el estudio que elegiste encontramos $providerCount proveedor${providerCount == 1 ? '' : 'es'}. Selecciona una empresa para consultar todas sus coincidencias.'
        : ambiguousCount > 0
        ? ambiguousCount == 1
              ? 'Encontramos una opción que necesita confirmación. Elige el nombre completo de tu orden para consultar sus opciones.'
              : 'Encontramos $ambiguousCount opciones que necesitan confirmación. Elige el nombre completo de tu orden para consultar sus opciones.'
        : providerCount == 0
        ? 'El catálogo reconoce $serviceCount estudio${serviceCount == 1 ? '' : 's'}, pero no hay una oferta vigente para mostrar.'
        : 'Identificamos $serviceCount estudio${serviceCount == 1 ? '' : 's'} en $providerCount proveedor${providerCount == 1 ? '' : 'es'}. Selecciona una empresa para comparar sus sucursales.';
    return Card(
      color: Theme.of(context).colorScheme.primaryContainer,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              Icons.fact_check_outlined,
              color: Theme.of(context).colorScheme.onPrimaryContainer,
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Esto es lo que encontramos',
                    style: TextStyle(fontWeight: FontWeight.w800),
                  ),
                  const SizedBox(height: 4),
                  Text(text),
                  const SizedBox(height: 4),
                  Text(
                    'Cada precio conserva su fuente y fecha. “Revisión necesaria” no es una equivalencia confirmada.',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ProviderGroup {
  _ProviderGroup(this.key, this.name);

  final String key;
  final String name;
  final Map<String, _BranchGroup> branches = <String, _BranchGroup>{};

  int get offerCount =>
      branches.values.fold(0, (sum, branch) => sum + branch.offers.length);
  int get serviceCount => branches.values
      .expand((branch) => branch.offers)
      .map((entry) => entry.service.id)
      .toSet()
      .length;
  int get branchCount =>
      branches.values.where((branch) => !branch.isUnscoped).length;
  bool get hasUnscopedBranch =>
      branches.values.any((branch) => branch.isUnscoped);

  String get branchSummary {
    final confirmed = branchCount;
    if (hasUnscopedBranch && confirmed > 0) {
      return '$confirmed sucursal${confirmed == 1 ? '' : 'es'} · alcance de red por confirmar';
    }
    if (hasUnscopedBranch) return 'Sucursal por confirmar';
    return '$confirmed sucursal${confirmed == 1 ? '' : 'es'}';
  }
}

class _BranchGroup {
  _BranchGroup(this.key, this.name, {this.isUnscoped = false});

  final String key;
  final String name;
  final bool isUnscoped;
  final List<_ProviderServiceOffer> offers = <_ProviderServiceOffer>[];
  String? get address {
    for (final entry in offers) {
      if (entry.offer.locationAddress != null) return entry.offer.locationAddress;
    }
    return null;
  }
}

class _ProviderServiceOffer {
  _ProviderServiceOffer(this.service, this.offer);

  final SearchService service;
  final SearchOffer offer;
}

List<_ProviderGroup> _providerGroups(List<SearchService> services) {
  final groups = <String, _ProviderGroup>{};
  for (final service in services) {
    if (service.resolutionStatus == 'ambiguous' ||
        service.resolutionStatus == 'no_match') {
      continue;
    }
    for (final offer in service.offers) {
      final providerKey =
          offer.providerId ?? offer.providerName.trim().toLowerCase();
      final provider = groups.putIfAbsent(
        providerKey,
        () => _ProviderGroup(providerKey, offer.providerName),
      );
      final branchKey = offer.locationId ?? offer.locationName ?? 'unscoped';
      final branch = provider.branches.putIfAbsent(
        branchKey,
        () => _BranchGroup(
          branchKey,
          offer.locationName ?? 'Red del proveedor · sucursal por confirmar',
          isUnscoped: offer.locationId == null,
        ),
      );
      branch.offers.add(_ProviderServiceOffer(service, offer));
    }
  }
  return groups.values.toList(growable: false);
}

class _ProviderPicker extends StatelessWidget {
  const _ProviderPicker({
    required this.groups,
    required this.selectedKey,
    required this.onSelected,
    this.scrollable = false,
  });

  final List<_ProviderGroup> groups;
  final String? selectedKey;
  final ValueChanged<String> onSelected;
  final bool scrollable;

  @override
  Widget build(BuildContext context) {
    final entries = groups
        .map(
          (group) => Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: ListTile(
              selected: group.key == selectedKey,
              selectedTileColor: Theme.of(
                context,
              ).colorScheme.primaryContainer.withValues(alpha: .55),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
              ),
              onTap: () => onSelected(group.key),
              leading: CircleAvatar(child: Text('${group.offerCount}')),
              title: Text(
                group.name,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
              subtitle: Text(
                '${group.serviceCount} estudio${group.serviceCount == 1 ? '' : 's'} · ${group.branchSummary}',
              ),
              trailing: const Icon(Icons.chevron_right),
            ),
          ),
        )
        .toList(growable: false);
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.all(10),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(8, 4, 8, 8),
              child: Text(
                'Proveedores encontrados',
                style: Theme.of(
                  context,
                ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
              ),
            ),
            if (scrollable)
              Expanded(child: ListView(children: entries))
            else
              ...entries,
          ],
        ),
      ),
    );
  }
}

/// A separate mobile route keeps the original search and scroll state mounted.
/// It displays the existing grouped offers without another query or price merge.
class _ProviderMatchesScreen extends StatelessWidget {
  const _ProviderMatchesScreen({
    required this.group,
    required this.studyNumbers,
    required this.api,
    required this.preferences,
    this.branch,
  });

  final _ProviderGroup group;
  final _BranchGroup? branch;
  final Map<String, int> studyNumbers;
  final PatientApiClient? api;
  final PatientPreferences? preferences;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(branch?.name ?? group.name)),
    body: SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(18),
        child: branch == null
            ? _ProviderDetails(
                group: group,
                studyNumbers: studyNumbers,
                api: api,
                preferences: preferences,
                onBranchSelected: (selectedBranch) {
                  Navigator.of(context).push<void>(
                    MaterialPageRoute(
                      builder: (_) => _ProviderMatchesScreen(
                        group: group,
                        branch: selectedBranch,
                        studyNumbers: studyNumbers,
                        api: api,
                        preferences: preferences,
                      ),
                    ),
                  );
                },
              )
            : Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    group.name,
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  const SizedBox(height: 8),
                  Text(
                    branch!.isUnscoped
                        ? 'Coincidencias publicadas para la red del proveedor. La sucursal y la disponibilidad requieren confirmación.'
                        : 'Coincidencias publicadas para esta sucursal. Consulta las condiciones de cada estudio; una oferta de red no confirma disponibilidad en otra sede.',
                  ),
                  const SizedBox(height: 12),
                  _BranchCard(
                    branch: branch!,
                    studyNumbers: studyNumbers,
                    api: api,
                    preferences: preferences,
                  ),
                ],
              ),
      ),
    ),
  );
}

class _ProviderDetails extends StatelessWidget {
  const _ProviderDetails({
    required this.group,
    required this.studyNumbers,
    required this.api,
    required this.preferences,
    this.onBranchSelected,
  });

  final _ProviderGroup group;
  final Map<String, int> studyNumbers;
  final PatientApiClient? api;
  final PatientPreferences? preferences;
  final ValueChanged<_BranchGroup>? onBranchSelected;

  @override
  Widget build(BuildContext context) {
    final branches = group.branches.values.toList(growable: false);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Card(
          margin: EdgeInsets.zero,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(18, 16, 18, 14),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        group.name,
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        '${group.offerCount} coincidencia${group.offerCount == 1 ? '' : 's'} · ${group.branchSummary}',
                      ),
                    ],
                  ),
                ),
                const _StatusChip(status: 'encontrado'),
              ],
            ),
          ),
        ),
        const SizedBox(height: 10),
        Text(
          branches.length > 1
              ? 'Compara las sucursales y consulta las condiciones'
              : branches.first.isUnscoped
              ? 'Alcance publicado · sucursal por confirmar'
              : 'Información por sucursal',
          style: Theme.of(
            context,
          ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 4),
        Text(
          'Los estudios y precios pueden publicarse para varias sucursales. Confirma en la sede elegida que realiza el estudio.',
          style: Theme.of(context).textTheme.bodySmall,
        ),
        const SizedBox(height: 8),
        ...branches.map(
          (branch) => _BranchCard(
            branch: branch,
            studyNumbers: studyNumbers,
            api: api,
            preferences: preferences,
            onSelected: onBranchSelected == null
                ? null
                : () => onBranchSelected!(branch),
          ),
        ),
      ],
    );
  }
}

class _BranchCard extends StatelessWidget {
  const _BranchCard({
    required this.branch,
    required this.studyNumbers,
    required this.api,
    required this.preferences,
    this.onSelected,
  });

  final _BranchGroup branch;
  final Map<String, int> studyNumbers;
  final PatientApiClient? api;
  final PatientPreferences? preferences;
  final VoidCallback? onSelected;

  @override
  Widget build(BuildContext context) => Card(
    margin: const EdgeInsets.only(bottom: 8),
    child: Padding(
      padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ListTile(
            contentPadding: EdgeInsets.zero,
            onTap: onSelected,
            trailing: onSelected == null
                ? null
                : const Icon(Icons.chevron_right),
            leading: const Icon(Icons.location_on_outlined),
            title: Text(branch.name),
            subtitle: Text(
              '${branch.isUnscoped ? 'Sucursal por confirmar' : branch.address ?? 'Dirección no disponible'}\n${branch.offers.length} coincidencia${branch.offers.length == 1 ? '' : 's'}',
            ),
          ),
          ...branch.offers.map(
            (entry) => _ProviderServiceTile(
              entry: entry,
              studyNumber: studyNumbers[entry.service.id] ?? 1,
              api: api,
              preferences: preferences,
            ),
          ),
        ],
      ),
    ),
  );
}

class _ProviderServiceTile extends StatelessWidget {
  const _ProviderServiceTile({
    required this.entry,
    required this.studyNumber,
    required this.api,
    required this.preferences,
  });

  final _ProviderServiceOffer entry;
  final int studyNumber;
  final PatientApiClient? api;
  final PatientPreferences? preferences;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 8),
    child: Material(
      color: Theme.of(
        context,
      ).colorScheme.surfaceContainerHighest.withValues(alpha: .45),
      borderRadius: BorderRadius.circular(12),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _StudyBadge(number: studyNumber),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    entry.service.displayName,
                    style: const TextStyle(fontWeight: FontWeight.w800),
                  ),
                ),
                const SizedBox(width: 8),
                _StatusChip(status: _serviceMatchStatus(entry.service)),
              ],
            ),
            const SizedBox(height: 8),
            _OfferPricing(
              offer: entry.offer,
              serviceId: entry.service.id,
              api: api,
              preferences: preferences,
            ),
            const SizedBox(height: 4),
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              childrenPadding: const EdgeInsets.only(bottom: 8),
              dense: true,
              title: const Text('¿Qué es este estudio?'),
              children: [
                Align(
                  alignment: Alignment.centerLeft,
                  child: _ServiceDescription(service: entry.service),
                ),
              ],
            ),
          ],
        ),
      ),
    ),
  );
}

Map<String, int> _studyNumbers(List<SearchService> services) {
  final numbers = <String, int>{};
  for (final service in services) {
    numbers.putIfAbsent(service.id, () => numbers.length + 1);
  }
  return numbers;
}

class _StudyBadge extends StatelessWidget {
  const _StudyBadge({required this.number});

  final int number;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
    decoration: BoxDecoration(
      color: Theme.of(context).colorScheme.primaryContainer,
      borderRadius: BorderRadius.circular(999),
    ),
    child: Text(
      'Estudio $number',
      style: TextStyle(
        color: Theme.of(context).colorScheme.onPrimaryContainer,
        fontSize: 11,
        fontWeight: FontWeight.w800,
      ),
    ),
  );
}

class _ServiceDescription extends StatelessWidget {
  const _ServiceDescription({required this.service});

  final SearchService service;

  @override
  Widget build(BuildContext context) {
    final description = service.description;
    if (description == null) {
      return Text(
        'Descripción general en validación.',
        style: Theme.of(context).textTheme.bodySmall,
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(description, style: Theme.of(context).textTheme.bodyMedium),
        if (service.descriptionSourceUrl != null) ...[
          const SizedBox(height: 4),
          _ResponsiveActions(
            children: [
              TextButton.icon(
                onPressed: () => _open(service.descriptionSourceUrl!),
                style: TextButton.styleFrom(
                  padding: EdgeInsets.zero,
                  visualDensity: VisualDensity.compact,
                ),
                icon: const Icon(Icons.info_outline, size: 16),
                label: const Text('Información general · MedlinePlus'),
              ),
            ],
          ),
        ],
      ],
    );
  }
}

class _StudyChoices extends StatelessWidget {
  const _StudyChoices({required this.services, required this.onSelect});

  final List<SearchService> services;
  final ValueChanged<SearchSuggestion> onSelect;

  @override
  Widget build(BuildContext context) {
    final candidates = <String, SearchService>{};
    for (final service in services) {
      if (service.resolutionStatus == 'ambiguous' ||
          service.resolutionStatus == 'no_match') {
        candidates.putIfAbsent(service.id, () => service);
      }
    }
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Elige el nombre que aparece en tu orden',
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 6),
            const Text(
              'Estas son opciones posibles. Selecciona y confirma la que coincida con tu orden para consultar sus opciones. Si no coincide ninguna, escribe el nombre completo.',
            ),
            for (final service in candidates.values) ...[
              const SizedBox(height: 14),
              Text(
                service.displayName,
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 6),
              _ResponsiveActions(
                children: [
                  OutlinedButton.icon(
                    onPressed: () => onSelect(
                      SearchSuggestion(
                        itemId: service.id,
                        displayName: service.displayName,
                      ),
                    ),
                    icon: const Icon(Icons.check_circle_outline),
                    label: const Text('Seleccionar este estudio'),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _ServiceSummaries extends StatelessWidget {
  const _ServiceSummaries({required this.services, required this.studyNumbers});

  final List<SearchService> services;
  final Map<String, int> studyNumbers;

  @override
  Widget build(BuildContext context) {
    final unique = <String, SearchService>{};
    for (final service in services) {
      unique.putIfAbsent(service.id, () => service);
    }
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              unique.length == 1
                  ? 'Sobre este estudio'
                  : 'Sobre los estudios encontrados',
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 10),
            ...unique.values.map(
              (service) => Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        _StudyBadge(number: studyNumbers[service.id] ?? 1),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            service.displayName,
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 4),
                    _ServiceDescription(service: service),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

String _serviceMatchStatus(SearchService service) {
  if (service.selectionMethod == 'user_confirmed') return 'Elegido por ti';
  if (service.resolutionStatus == 'ambiguous') return 'ambiguous';
  if (service.confidence >= .995) return 'exact';
  return '${(service.confidence * 100).toStringAsFixed(0)}% match';
}

class _UnmatchedServices extends StatelessWidget {
  const _UnmatchedServices({required this.services});
  final List<SearchService> services;

  @override
  Widget build(BuildContext context) => Card(
    color: Theme.of(context).colorScheme.tertiaryContainer,
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Estudios reconocidos sin oferta vigente',
            style: TextStyle(fontWeight: FontWeight.w800),
          ),
          const SizedBox(height: 4),
          const Text(
            'Los identificamos en el catálogo, pero no hay un precio o proveedor publicado para mostrar.',
          ),
          const SizedBox(height: 10),
          ...services.map(
            (service) => ListTile(
              contentPadding: EdgeInsets.zero,
              leading: const Icon(Icons.info_outline),
              title: Text(service.displayName),
              subtitle: Text(_serviceMatchStatus(service)),
            ),
          ),
        ],
      ),
    ),
  );
}

class ServiceCard extends StatelessWidget {
  const ServiceCard({super.key, required this.service});
  final SearchService service;
  @override
  Widget build(BuildContext context) => SizedBox(
    width: double.infinity,
    child: Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Text(
                    service.displayName,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                _StatusChip(
                  status: service.resolutionStatus == 'ambiguous'
                      ? 'ambiguous'
                      : '${(service.confidence * 100).toStringAsFixed(0)}% match',
                ),
              ],
            ),
            const SizedBox(height: 14),
            if (service.offers.isEmpty)
              const Text('No hay una oferta comercial vigente para mostrar.'),
            ...service.offers.map(
              (offer) => _OfferRow(offer: offer, serviceId: service.id),
            ),
          ],
        ),
      ),
    ),
  );
}

class _OfferRow extends StatelessWidget {
  const _OfferRow({required this.offer, required this.serviceId});
  final SearchOffer offer;
  final String serviceId;
  @override
  Widget build(BuildContext context) => SizedBox(
    width: double.infinity,
    child: Container(
      margin: const EdgeInsets.only(top: 8),
      padding: const EdgeInsets.all(13),
      decoration: BoxDecoration(
        color: Theme.of(
          context,
        ).colorScheme.surfaceContainerHighest.withValues(alpha: .45),
        borderRadius: BorderRadius.circular(13),
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final identity = _OfferIdentity(offer: offer);
          final pricing = _OfferPricing(offer: offer, serviceId: serviceId);
          if (constraints.maxWidth < 520) {
            return Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                identity,
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: Align(
                    alignment: Alignment.centerRight,
                    child: pricing,
                  ),
                ),
              ],
            );
          }
          return Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(child: identity),
              const SizedBox(width: 16),
              Expanded(
                child: Align(alignment: Alignment.topRight, child: pricing),
              ),
            ],
          );
        },
      ),
    ),
  );
}

class _OfferIdentity extends StatelessWidget {
  const _OfferIdentity({required this.offer});
  final SearchOffer offer;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        offer.providerName,
        style: const TextStyle(fontWeight: FontWeight.w700),
      ),
      Text(
        offer.locationName ?? 'Sin sucursal vinculada',
        style: Theme.of(context).textTheme.bodySmall,
      ),
      if (offer.locationId != null)
        Text(
          offer.locationAddress ?? 'Dirección no disponible',
          style: Theme.of(context).textTheme.bodySmall,
        ),
      if (offer.distanceMeters != null)
        Text(
          _distance(offer.distanceMeters!),
          style: Theme.of(context).textTheme.bodySmall,
        ),
    ],
  );
}

class _OfferPricing extends StatelessWidget {
  const _OfferPricing({
    required this.offer,
    required this.serviceId,
    this.api,
    this.preferences,
  });
  final SearchOffer offer;
  final String serviceId;
  final PatientApiClient? api;
  final PatientPreferences? preferences;

  @override
  Widget build(BuildContext context) {
    final online = _priceForType(offer, 'online');
    final inBranch = _priceForType(offer, 'regular');
    final availablePrices = offer.prices.isNotEmpty
        ? offer.prices
        : <SearchPrice>[
            if (offer.amountMinor != null)
              SearchPrice(
                type: offer.priceType,
                key: offer.priceKey,
                amountMinor: offer.amountMinor,
                currency: offer.currency,
              ),
          ];
    final memberPrices = availablePrices
        .where((price) => price.type == 'member' && price.amountMinor != null)
        .toList(growable: false);
    final otherPrices = availablePrices
        .where(
          (price) =>
              price.amountMinor != null &&
              price.type != 'online' &&
              price.type != 'regular' &&
              price.type != 'member',
        )
        .toList(growable: false);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(
              child: _PriceCard(
                label: 'En línea',
                hint: 'Tarifa publicada por internet',
                icon: Icons.language,
                price: online,
                color: Theme.of(context).colorScheme.primary,
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: _PriceCard(
                label: 'En sucursal',
                hint: 'Precio regular en clínica',
                icon: Icons.storefront_outlined,
                price: inBranch,
                color: Theme.of(context).colorScheme.secondary,
              ),
            ),
          ],
        ),
        if (memberPrices.isNotEmpty) ...[
          const SizedBox(height: 8),
          DecoratedBox(
            decoration: BoxDecoration(
              border: Border.all(
                color: Theme.of(context).colorScheme.outlineVariant,
              ),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Con tarjeta o membresía',
                    style: Theme.of(context).textTheme.labelLarge,
                  ),
                  const SizedBox(height: 4),
                  for (final price in memberPrices)
                    Text(
                      '${_conditionalPriceLabel(price)}: ${_money(price.amountMinor!, price.currency ?? offer.currency ?? 'MXN')}',
                    ),
                  const SizedBox(height: 4),
                  Text(
                    'Requiere la tarjeta o membresía indicada por el proveedor. Confirma sus condiciones.',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
            ),
          ),
        ],
        if (otherPrices.isNotEmpty) ...[
          const SizedBox(height: 7),
          Wrap(
            alignment: WrapAlignment.end,
            spacing: 8,
            runSpacing: 4,
            children: otherPrices
                .map(
                  (price) => Text(
                    '${_conditionalPriceLabel(price)}: ${_money(price.amountMinor!, price.currency ?? offer.currency ?? 'MXN')}',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                )
                .toList(growable: false),
          ),
        ],
        if (offer.amountMinor != null && offer.locationName == null)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
              'Precio no asociado a una sucursal',
              textAlign: TextAlign.right,
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ),
        if (offer.lastSeenAt != null)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
              'Fuente actualizada ${_date(offer.lastSeenAt!)}',
              textAlign: TextAlign.right,
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ),
        if (_offerHasLink(offer))
          _OfferLinks(
            offer: offer,
            serviceId: serviceId,
            api: api,
            preferences: preferences,
          )
        else
          Text(
            'Fuente no disponible',
            textAlign: TextAlign.right,
            style: Theme.of(context).textTheme.bodySmall,
          ),
      ],
    );
  }
}

class _PriceCard extends StatelessWidget {
  const _PriceCard({
    required this.label,
    required this.hint,
    required this.icon,
    required this.price,
    required this.color,
  });

  final String label;
  final String hint;
  final IconData icon;
  final SearchPrice? price;
  final Color color;

  @override
  Widget build(BuildContext context) => Container(
    height: 96,
    padding: const EdgeInsets.all(10),
    decoration: BoxDecoration(
      color: color.withValues(alpha: .08),
      border: Border.all(color: color.withValues(alpha: .65)),
      borderRadius: BorderRadius.circular(12),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(icon, size: 16, color: color),
            const SizedBox(width: 5),
            Expanded(
              child: Text(
                label,
                maxLines: 1,
                style: TextStyle(color: color, fontWeight: FontWeight.w800),
              ),
            ),
          ],
        ),
        const Spacer(),
        FittedBox(
          fit: BoxFit.scaleDown,
          alignment: Alignment.centerLeft,
          child: Text(
            price?.amountMinor == null
                ? 'No publicado'
                : _money(price!.amountMinor!, price!.currency ?? 'MXN'),
            style: Theme.of(
              context,
            ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w900),
          ),
        ),
        Text(
          hint,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: Theme.of(context).textTheme.labelSmall,
        ),
      ],
    ),
  );
}

bool _offerHasLink(SearchOffer offer) =>
    (offer.sourceUrl != null && offer.sourceUrl != offer.bookingUrl) ||
    (offer.studyUrl != null && offer.studyUrl != offer.bookingUrl) ||
    (offer.locationUrl != null && offer.locationUrl != offer.bookingUrl) ||
    (_patientBookingEnabled && offer.bookingUrl != null);

class _OfferLinks extends StatelessWidget {
  const _OfferLinks({
    required this.offer,
    required this.serviceId,
    this.api,
    this.preferences,
  });

  final SearchOffer offer;
  final String serviceId;
  final PatientApiClient? api;
  final PatientPreferences? preferences;

  void _trackAndOpen(String url, String linkType) {
    final providerId = offer.providerId;
    final telemetry = api;
    final settings = preferences;
    if (providerId != null && telemetry != null && settings != null) {
      unawaited(
        telemetry.recordOfferClick(
          consentGiven: settings.consentGiven,
          anonymousId: settings.consentGiven ? settings.anonymousId : '',
          offerId: offer.id,
          serviceId: serviceId,
          providerBrandId: providerId,
          providerLocationId: offer.locationId,
          linkType: linkType,
          surface: kIsWeb
              ? 'pwa'
              : defaultTargetPlatform == TargetPlatform.iOS
              ? 'ios'
              : 'android',
        ),
      );
    }
    unawaited(_open(url));
  }

  @override
  Widget build(BuildContext context) {
    final bookingUrl = _patientBookingEnabled ? offer.bookingUrl : null;
    // Older responses can duplicate a booking destination as a study link.
    // That does not make it an informational study page or retain the branch.
    final studyUrl = offer.studyUrl == offer.bookingUrl ? null : offer.studyUrl;
    final sourceUrl = offer.sourceUrl == offer.bookingUrl
        ? null
        : offer.sourceUrl;
    final locationUrl = offer.locationUrl == offer.bookingUrl
        ? null
        : offer.locationUrl;
    final primaryUrl = bookingUrl ?? sourceUrl ?? studyUrl ?? locationUrl;
    if (primaryUrl == null) return const SizedBox.shrink();
    final capability = offer.studyUrl != null && studyUrl == null
        ? locationUrl != null
              ? 'location_only'
              : 'provider_only'
        : offer.linkCapability;
    final primaryLabel = bookingUrl != null
        ? 'Agendar estudio'
        : switch (capability) {
            'study_and_location' => 'Ver estudio y sucursal',
            'study_only' => 'Ver estudio',
            'location_only' => 'Abrir sucursal',
            'provider_only' => 'Abrir sitio del proveedor',
            _ =>
              offer.locationName == null
                  ? 'Ver fuente del proveedor'
                  : 'Consultar proveedor',
          };
    final links = <Widget>[
      TextButton.icon(
        onPressed: () => _trackAndOpen(
          primaryUrl,
          bookingUrl != null
              ? 'booking'
              : capability == 'study_only' || capability == 'study_and_location'
              ? 'study'
              : capability == 'location_only'
              ? 'location'
              : 'provider',
        ),
        icon: const Icon(Icons.open_in_new, size: 16),
        label: Text(primaryLabel),
      ),
    ];
    if (studyUrl != null && studyUrl != primaryUrl) {
      links.add(
        TextButton(
          onPressed: () => _trackAndOpen(studyUrl, 'study'),
          child: const Text('Ver estudio'),
        ),
      );
    }
    if (locationUrl != null && locationUrl != primaryUrl) {
      links.add(
        TextButton(
          onPressed: () => _trackAndOpen(locationUrl, 'location'),
          child: const Text('Ver sucursal'),
        ),
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.end,
      children: [
        _ResponsiveActions(children: links),
        Text(
          'El proveedor puede pedir seleccionar de nuevo el estudio y la sucursal. Confirma ahí la disponibilidad y el precio.',
          textAlign: TextAlign.right,
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ],
    );
  }
}

SearchPrice? _priceForType(SearchOffer offer, String type) {
  for (final price in offer.prices) {
    if (price.type == type && price.amountMinor != null) return price;
  }
  if (offer.priceType == type && offer.amountMinor != null) {
    return SearchPrice(
      type: offer.priceType,
      key: offer.priceKey,
      amountMinor: offer.amountMinor,
      currency: offer.currency,
      lastSeenAt: offer.lastSeenAt,
    );
  }
  return null;
}

String? _priceTypeLabel(String? value) => switch (value) {
  'online' => 'Precio en línea',
  'regular' => 'Precio en sucursal',
  'promo' => 'Promoción',
  'member' => 'Membresía',
  'cash' => 'Pago en efectivo',
  'from' => 'Desde',
  'insurance' => 'Con seguro',
  null || '' => null,
  'other' => 'Otra tarifa',
  _ => 'Otra tarifa',
};

String _conditionalPriceLabel(SearchPrice price) =>
    switch ((price.type, price.key)) {
      ('member', 'blue_card') => 'Con tarjeta azul',
      ('member', 'gold_card') => 'Con tarjeta dorada',
      ('member', _) => 'Con membresía',
      ('other', 'prepaid') => 'Con prepago',
      _ => _priceTypeLabel(price.type) ?? 'Otra tarifa',
    };

class _FeedbackInvitation extends StatelessWidget {
  const _FeedbackInvitation({required this.onSend, required this.onDismiss});

  final VoidCallback onSend;
  final VoidCallback onDismiss;

  @override
  Widget build(BuildContext context) => Card(
    color: Theme.of(context).colorScheme.primaryContainer,
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(Icons.chat_bubble_outline),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  '¿Esto te ayudó?',
                  style: TextStyle(fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 4),
                const Text(
                  'Son tres preguntas breves. No envíes nombres, recetas ni información médica.',
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    FilledButton(
                      onPressed: onSend,
                      child: const Text('Dar mi opinión'),
                    ),
                    TextButton(
                      onPressed: onDismiss,
                      child: const Text('Ahora no'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    ),
  );
}

class FeedbackSheet extends StatefulWidget {
  const FeedbackSheet({
    super.key,
    required this.api,
    this.resultState = 'manual',
    this.resultCount = 0,
  });

  final PatientApiClient api;
  final String resultState;
  final int resultCount;

  @override
  State<FeedbackSheet> createState() => _FeedbackSheetState();
}

class _FeedbackSheetState extends State<FeedbackSheet> {
  final _comment = TextEditingController();
  String? _experience;
  String? _helpful;
  String? _expected;
  final Set<String> _reasons = <String>{};
  bool _adultConfirmed = false;
  bool _sending = false;
  bool _sent = false;
  String? _error;

  bool get _closedAndroid => _prueviaChannel == 'closed_android';
  bool get _canSend =>
      _experience != null &&
      _helpful != null &&
      _expected != null &&
      (!_closedAndroid || _comment.text.trim().isEmpty || _adultConfirmed) &&
      !_sending;

  @override
  void dispose() {
    _comment.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_canSend) return;
    setState(() {
      _sending = true;
      _error = null;
    });
    try {
      await widget.api.submitFeedback(
        experience: _experience!,
        helpful: _helpful!,
        expected: _expected!,
        reasons: _reasons.toList(growable: false),
        surface: _feedbackSurface(),
        channel: _closedAndroid ? 'closed_android' : 'public',
        resultState: widget.resultState,
        resultCount: widget.resultCount,
        appVersion: _appVersion,
        comment: _closedAndroid ? _comment.text : null,
        adultConfirmed: _adultConfirmed,
      );
      if (mounted) setState(() => _sent = true);
    } on PatientApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } catch (_) {
      if (mounted) {
        setState(
          () =>
              _error = 'No pudimos enviar tu comentario. Inténtalo nuevamente.',
        );
      }
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_sent) {
      return Padding(
        padding: const EdgeInsets.fromLTRB(24, 20, 24, 32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.check_circle_outline,
              size: 46,
              color: Theme.of(context).colorScheme.primary,
            ),
            const SizedBox(height: 12),
            Text(
              'Gracias por ayudarnos a mejorar',
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 8),
            const Text(
              'Tu opinión se guardó sin tu búsqueda ni tus datos personales.',
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 18),
            FilledButton(
              onPressed: () => Navigator.of(context).pop(),
              child: const Text('Cerrar'),
            ),
          ],
        ),
      );
    }
    return SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(
        24,
        8,
        24,
        28 + MediaQuery.viewInsetsOf(context).bottom,
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 620),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                'Ayúdanos a mejorar Pruevia',
                style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                  fontWeight: FontWeight.w800,
                ),
              ),
              const SizedBox(height: 6),
              const Text(
                'No guardaremos el estudio que buscaste. Evita compartir nombres, recetas, teléfonos o información médica.',
              ),
              const SizedBox(height: 20),
              _FeedbackQuestion(
                label: '¿Te gustó la experiencia?',
                value: _experience,
                options: const {
                  'yes': 'Sí',
                  'partly': 'Parcialmente',
                  'no': 'No',
                },
                onChanged: (value) => setState(() => _experience = value),
              ),
              _FeedbackQuestion(
                label: '¿Te ayudó a encontrar una opción?',
                value: _helpful,
                options: const {
                  'yes': 'Sí',
                  'partly': 'Parcialmente',
                  'no': 'No',
                  'not_applicable': 'No aplica',
                },
                onChanged: (value) => setState(() => _helpful = value),
              ),
              _FeedbackQuestion(
                label: '¿Coincidió con lo que esperabas?',
                value: _expected,
                options: const {
                  'yes': 'Sí',
                  'partly': 'Parcialmente',
                  'no': 'No',
                },
                onChanged: (value) => setState(() => _expected = value),
              ),
              const Text(
                '¿Qué podríamos mejorar? (opcional)',
                style: TextStyle(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 8),
              _FeedbackReasonChips(
                selected: _reasons,
                onChanged: () => setState(() {}),
              ),
              if (_closedAndroid) ...[
                const SizedBox(height: 14),
                TextField(
                  controller: _comment,
                  maxLength: 500,
                  minLines: 3,
                  maxLines: 5,
                  onChanged: (_) => setState(() {}),
                  decoration: const InputDecoration(
                    labelText: 'Comentario opcional para la prueba cerrada',
                    hintText:
                        'Describe tu experiencia sin incluir datos médicos.',
                    alignLabelWithHint: true,
                  ),
                ),
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  value: _adultConfirmed,
                  onChanged: (value) =>
                      setState(() => _adultConfirmed = value == true),
                  title: const Text('Confirmo que tengo 18 años o más'),
                  subtitle: const Text(
                    'Es necesario para enviar texto libre en esta prueba cerrada.',
                  ),
                ),
              ],
              if (_error != null) ...[
                const SizedBox(height: 10),
                _ErrorBanner(message: _error!),
              ],
              const SizedBox(height: 18),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: _canSend ? _submit : null,
                  child: Text(_sending ? 'Enviando…' : 'Enviar comentarios'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _FeedbackQuestion extends StatelessWidget {
  const _FeedbackQuestion({
    required this.label,
    required this.value,
    required this.options,
    required this.onChanged,
  });

  final String label;
  final String? value;
  final Map<String, String> options;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 18),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 8),
        Wrap(
          spacing: 7,
          runSpacing: 7,
          children: options.entries
              .map(
                (entry) => ChoiceChip(
                  label: Text(entry.value),
                  selected: value == entry.key,
                  onSelected: (_) => onChanged(entry.key),
                ),
              )
              .toList(growable: false),
        ),
      ],
    ),
  );
}

class _FeedbackReasonChips extends StatelessWidget {
  const _FeedbackReasonChips({required this.selected, required this.onChanged});

  final Set<String> selected;
  final VoidCallback onChanged;

  static const options = {
    'repeated_information': 'Información repetida',
    'missing_price': 'Falta precio',
    'wrong_branch': 'Sucursal incorrecta',
    'unrelated_result': 'Resultado no relacionado',
    'unclear_information': 'Información poco clara',
    'other': 'Otro',
  };

  @override
  Widget build(BuildContext context) => Wrap(
    spacing: 7,
    runSpacing: 7,
    children: options.entries
        .map(
          (entry) => FilterChip(
            label: Text(entry.value),
            selected: selected.contains(entry.key),
            onSelected: (enabled) {
              if (enabled) {
                selected.add(entry.key);
              } else {
                selected.remove(entry.key);
              }
              onChanged();
            },
          ),
        )
        .toList(growable: false),
  );
}

String _feedbackSurface() {
  if (kIsWeb) return 'pwa';
  return switch (defaultTargetPlatform) {
    TargetPlatform.android => 'android',
    TargetPlatform.iOS => 'ios',
    _ => 'web',
  };
}

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({
    super.key,
    required this.preferences,
    required this.themeMode,
    required this.onThemeChanged,
    required this.onConsentRevoked,
    required this.onFeedback,
    required this.analyticsEnabled,
    this.privacyPolicyUrl = _privacyPolicyUrl,
    this.supportEmail = _supportEmail,
  });
  final PatientPreferences preferences;
  final ThemeMode themeMode;
  final Future<void> Function(ThemeMode mode) onThemeChanged;
  final Future<void> Function() onConsentRevoked;
  final VoidCallback onFeedback;
  final bool analyticsEnabled;
  final String privacyPolicyUrl;
  final String supportEmail;
  @override
  Widget build(BuildContext context) {
    final policyUri = privacyPolicyUri(privacyPolicyUrl);
    final mailUri = supportMailUri(supportEmail);
    return _PageFrame(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const _Eyebrow('PRIVACIDAD Y PREFERENCIAS'),
          Text(
            'Ajustes',
            style: Theme.of(
              context,
            ).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w800),
          ),
          const SizedBox(height: 22),
          Card(
            child: Column(
              children: [
                ListTile(
                  title: const Text('Apariencia'),
                  subtitle: const Text(
                    'Se aplica a la PWA y a futuras apps móviles',
                  ),
                  leading: const Icon(Icons.palette_outlined),
                  trailing: DropdownButton<ThemeMode>(
                    value: themeMode,
                    underline: const SizedBox(),
                    items: const [
                      DropdownMenuItem(
                        value: ThemeMode.system,
                        child: Text('Sistema'),
                      ),
                      DropdownMenuItem(
                        value: ThemeMode.light,
                        child: Text('Claro'),
                      ),
                      DropdownMenuItem(
                        value: ThemeMode.dark,
                        child: Text('Oscuro'),
                      ),
                    ],
                    onChanged: (value) {
                      if (value != null) onThemeChanged(value);
                    },
                  ),
                ),
                if (_productFeedbackEnabled) ...[
                  const Divider(height: 1),
                  ListTile(
                    leading: const Icon(Icons.chat_bubble_outline),
                    onTap: onFeedback,
                    title: const Text('Enviar comentarios'),
                    subtitle: const Text(
                      'Cuéntanos si Pruevia te ayudó, sin compartir datos médicos.',
                    ),
                    trailing: const Icon(Icons.chevron_right),
                  ),
                ],
                if (policyUri != null) ...[
                  const Divider(height: 1),
                  ListTile(
                    leading: const Icon(Icons.policy_outlined),
                    onTap: () => _launchTrustedContact(policyUri),
                    title: const Text('Aviso de privacidad'),
                    subtitle: const Text(
                      'Consulta cómo protegemos y tratamos tu información.',
                    ),
                    trailing: const Icon(Icons.open_in_new),
                  ),
                ],
                if (mailUri != null) ...[
                  const Divider(height: 1),
                  ListTile(
                    leading: const Icon(Icons.support_agent_outlined),
                    onTap: () => _launchTrustedContact(mailUri),
                    title: const Text('Contactar soporte'),
                    subtitle: Text(supportEmail.trim().toLowerCase()),
                    trailing: const Icon(Icons.open_in_new),
                  ),
                ],
                const Divider(height: 1),
                const ListTile(
                  leading: Icon(Icons.shield_outlined),
                  title: Text('Datos sensibles'),
                  subtitle: Text(
                    'Pruevia no guarda recetas, fotos OCR ni resultados en este dispositivo.',
                  ),
                ),
                if (analyticsEnabled) ...[
                  const Divider(height: 1),
                  ListTile(
                    leading: const Icon(Icons.delete_outline),
                    onTap: preferences.consentGiven ? onConsentRevoked : null,
                    title: const Text('Consentimiento anónimo'),
                    subtitle: Text(
                      preferences.consentGiven
                          ? 'Activo para mejorar el producto sin guardar texto médico.'
                          : 'No concedido.',
                    ),
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Primary search/order actions fill the available content width on mobile.
/// Wider layouts retain compact buttons that wrap when needed.
class _ResponsiveActions extends StatelessWidget {
  const _ResponsiveActions({required this.children});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      if (constraints.maxWidth >= 560) {
        return Wrap(spacing: 10, runSpacing: 10, children: children);
      }
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (var index = 0; index < children.length; index++) ...[
            if (index > 0) const SizedBox(height: 10),
            ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 52),
              child: SizedBox(width: double.infinity, child: children[index]),
            ),
          ],
        ],
      );
    },
  );
}

class _PageFrame extends StatefulWidget {
  const _PageFrame({required this.child}) : slivers = null;
  const _PageFrame.slivers({required this.slivers}) : child = null;
  final Widget? child;
  final List<Widget>? slivers;
  @override
  State<_PageFrame> createState() => _PageFrameState();
}

class _PageFrameState extends State<_PageFrame> {
  final _scrollController = ScrollController();
  final _focusNode = FocusNode();

  @override
  void initState() {
    super.initState();
    // Browser buttons and text fields can keep primary focus after a search.
    // A hardware-key handler lets page navigation still reach this page's
    // scroll controller without stealing arrow keys from an editable field.
    HardwareKeyboard.instance.addHandler(_handleGlobalKey);
  }

  @override
  void dispose() {
    HardwareKeyboard.instance.removeHandler(_handleGlobalKey);
    _scrollController.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  void _scrollBy(double factor) {
    if (!_scrollController.hasClients) return;
    final position = _scrollController.position;
    final target = (position.pixels + position.viewportDimension * factor)
        .clamp(0.0, position.maxScrollExtent);
    _scrollController.animateTo(
      target,
      duration: const Duration(milliseconds: 160),
      curve: Curves.easeOut,
    );
  }

  void _scrollTo(double value) {
    if (!_scrollController.hasClients) return;
    final position = _scrollController.position;
    _scrollController.animateTo(
      value.clamp(0.0, position.maxScrollExtent),
      duration: const Duration(milliseconds: 160),
      curve: Curves.easeOut,
    );
  }

  bool _handleGlobalKey(KeyEvent event) {
    // On Flutter web the browser may leave focus on the canvas or on a button
    // even though this page owns the scroll view. Handle navigation keys at
    // the app level and only opt out while the user is editing text.
    if (event is! KeyDownEvent) return false;
    final primaryContext = FocusManager.instance.primaryFocus?.context;
    if (primaryContext?.widget is EditableText ||
        primaryContext?.findAncestorWidgetOfExactType<EditableText>() != null) {
      return false;
    }
    switch (event.logicalKey) {
      case LogicalKeyboardKey.pageDown:
        _scrollBy(.9);
        return true;
      case LogicalKeyboardKey.pageUp:
        _scrollBy(-.9);
        return true;
      case LogicalKeyboardKey.arrowDown:
        _scrollBy(.15);
        return true;
      case LogicalKeyboardKey.arrowUp:
        _scrollBy(-.15);
        return true;
      case LogicalKeyboardKey.home:
        _scrollTo(0);
        return true;
      case LogicalKeyboardKey.end:
        if (_scrollController.hasClients) {
          _scrollTo(_scrollController.position.maxScrollExtent);
        }
        return true;
      default:
        return false;
    }
  }

  void _requestScrollFocus() {
    final focusedWidget = FocusManager.instance.primaryFocus?.context?.widget;
    if (focusedWidget is EditableText) return;
    _focusNode.requestFocus();
  }

  @override
  Widget build(BuildContext context) => SafeArea(
    child: CallbackShortcuts(
      bindings: <ShortcutActivator, VoidCallback>{
        const SingleActivator(LogicalKeyboardKey.pageDown): () => _scrollBy(.9),
        const SingleActivator(LogicalKeyboardKey.pageUp): () => _scrollBy(-.9),
        const SingleActivator(LogicalKeyboardKey.arrowDown): () =>
            _scrollBy(.15),
        const SingleActivator(LogicalKeyboardKey.arrowUp): () =>
            _scrollBy(-.15),
        const SingleActivator(LogicalKeyboardKey.home): () => _scrollTo(0),
        const SingleActivator(LogicalKeyboardKey.end): () => _scrollTo(
          _scrollController.hasClients
              ? _scrollController.position.maxScrollExtent
              : 0,
        ),
      },
      child: Focus(
        autofocus: true,
        focusNode: _focusNode,
        child: Listener(
          onPointerDown: (_) => _requestScrollFocus(),
          onPointerSignal: (event) {
            if (event is PointerScrollEvent) _requestScrollFocus();
          },
          child: Scrollbar(
            controller: _scrollController,
            thumbVisibility: kIsWeb,
            interactive: kIsWeb,
            child: widget.slivers == null
                ? SingleChildScrollView(
                    controller: _scrollController,
                    primary: false,
                    padding: const EdgeInsets.fromLTRB(20, 12, 20, 48),
                    child: Center(
                      child: ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 1080),
                        child: widget.child,
                      ),
                    ),
                  )
                : LayoutBuilder(
                    builder: (context, constraints) {
                      final horizontalPadding = constraints.maxWidth > 1120
                          ? (constraints.maxWidth - 1080) / 2
                          : 20.0;
                      return CustomScrollView(
                        controller: _scrollController,
                        primary: false,
                        slivers: [
                          SliverPadding(
                            padding: EdgeInsets.fromLTRB(
                              horizontalPadding,
                              12,
                              horizontalPadding,
                              48,
                            ),
                            sliver: SliverMainAxisGroup(
                              slivers: widget.slivers!,
                            ),
                          ),
                        ],
                      );
                    },
                  ),
          ),
        ),
      ),
    ),
  );
}

class PrueviaLogo extends StatelessWidget {
  const PrueviaLogo({super.key, required this.compact});
  final bool compact;
  @override
  Widget build(BuildContext context) {
    final color = Theme.of(context).colorScheme.primary;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: compact ? 30 : 40,
          height: compact ? 30 : 40,
          decoration: BoxDecoration(
            color: color,
            borderRadius: BorderRadius.circular(compact ? 9 : 12),
          ),
          child: Center(
            child: CustomPaint(
              size: Size.square(compact ? 19 : 25),
              painter: _PrueviaMarkPainter(
                pageColor: Theme.of(context).colorScheme.onPrimary,
                cutoutColor: color,
              ),
            ),
          ),
        ),
        const SizedBox(width: 10),
        Text(
          'Pruevia',
          style: Theme.of(context).textTheme.titleLarge?.copyWith(
            fontWeight: FontWeight.w900,
            letterSpacing: -.5,
          ),
        ),
      ],
    );
  }
}

class _PrueviaMarkPainter extends CustomPainter {
  const _PrueviaMarkPainter({
    required this.pageColor,
    required this.cutoutColor,
  });

  final Color pageColor;
  final Color cutoutColor;

  @override
  void paint(Canvas canvas, Size size) {
    final scale = size.width / 256;
    final leftPage = Path()
      ..moveTo(32 * scale, 46 * scale)
      ..quadraticBezierTo(32 * scale, 32 * scale, 47 * scale, 34 * scale)
      ..cubicTo(
        87 * scale,
        38 * scale,
        116 * scale,
        49 * scale,
        128 * scale,
        68 * scale,
      )
      ..lineTo(128 * scale, 218 * scale)
      ..cubicTo(
        105 * scale,
        193 * scale,
        78 * scale,
        183 * scale,
        47 * scale,
        181 * scale,
      )
      ..quadraticBezierTo(32 * scale, 180 * scale, 32 * scale, 166 * scale)
      ..close();
    final rightPage = Path()
      ..moveTo(136 * scale, 68 * scale)
      ..cubicTo(
        150 * scale,
        49 * scale,
        181 * scale,
        36 * scale,
        218 * scale,
        24 * scale,
      )
      ..quadraticBezierTo(232 * scale, 20 * scale, 232 * scale, 36 * scale)
      ..lineTo(232 * scale, 157 * scale)
      ..quadraticBezierTo(232 * scale, 167 * scale, 221 * scale, 168 * scale)
      ..cubicTo(
        182 * scale,
        172 * scale,
        155 * scale,
        188 * scale,
        136 * scale,
        218 * scale,
      )
      ..close();
    final pagePaint = Paint()
      ..color = pageColor
      ..style = PaintingStyle.fill;
    canvas
      ..drawPath(leftPage, pagePaint)
      ..drawPath(rightPage, pagePaint);

    final letterP = Path()
      ..moveTo(56 * scale, 176 * scale)
      ..lineTo(56 * scale, 75 * scale)
      ..cubicTo(
        78 * scale,
        77 * scale,
        99 * scale,
        80 * scale,
        109 * scale,
        87 * scale,
      )
      ..cubicTo(
        121 * scale,
        95 * scale,
        126 * scale,
        107 * scale,
        124 * scale,
        120 * scale,
      )
      ..cubicTo(
        122 * scale,
        133 * scale,
        114 * scale,
        141 * scale,
        103 * scale,
        144 * scale,
      )
      ..cubicTo(
        93 * scale,
        146 * scale,
        83 * scale,
        143 * scale,
        74 * scale,
        140 * scale,
      )
      ..lineTo(74 * scale, 181 * scale)
      ..cubicTo(
        68 * scale,
        179 * scale,
        62 * scale,
        178 * scale,
        56 * scale,
        176 * scale,
      )
      ..close();
    final cutoutPaint = Paint()
      ..color = cutoutColor
      ..style = PaintingStyle.fill;
    canvas.drawPath(letterP, cutoutPaint);
    final letterPCounter = Path()
      ..moveTo(74 * scale, 94 * scale)
      ..lineTo(74 * scale, 121 * scale)
      ..cubicTo(
        84 * scale,
        123 * scale,
        93 * scale,
        127 * scale,
        99 * scale,
        125 * scale,
      )
      ..cubicTo(
        104 * scale,
        123 * scale,
        107 * scale,
        119 * scale,
        107 * scale,
        113 * scale,
      )
      ..cubicTo(
        107 * scale,
        106 * scale,
        104 * scale,
        101 * scale,
        98 * scale,
        99 * scale,
      )
      ..cubicTo(
        92 * scale,
        96 * scale,
        84 * scale,
        95 * scale,
        74 * scale,
        94 * scale,
      )
      ..close();
    canvas.drawPath(letterPCounter, pagePaint);

    final linePaint = Paint()
      ..color = cutoutColor
      ..style = PaintingStyle.stroke
      ..strokeWidth = 15 * scale
      ..strokeCap = StrokeCap.round;
    canvas
      ..drawLine(
        Offset(158 * scale, 95 * scale),
        Offset(210 * scale, 76 * scale),
        linePaint,
      )
      ..drawLine(
        Offset(158 * scale, 127 * scale),
        Offset(197 * scale, 113 * scale),
        linePaint,
      );
  }

  @override
  bool shouldRepaint(covariant _PrueviaMarkPainter oldDelegate) =>
      oldDelegate.pageColor != pageColor ||
      oldDelegate.cutoutColor != cutoutColor;
}

class _Eyebrow extends StatelessWidget {
  const _Eyebrow(this.text);
  final String text;
  @override
  Widget build(BuildContext context) => Text(
    text,
    style: Theme.of(context).textTheme.labelSmall?.copyWith(
      color: Theme.of(context).colorScheme.primary,
      fontWeight: FontWeight.w800,
      letterSpacing: 1.5,
    ),
  );
}

class _InfoCard extends StatelessWidget {
  const _InfoCard({
    required this.icon,
    required this.title,
    required this.text,
  });
  final IconData icon;
  final String title;
  final String text;
  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: Theme.of(context).colorScheme.primary),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 4),
                Text(text, style: Theme.of(context).textTheme.bodySmall),
              ],
            ),
          ),
        ],
      ),
    ),
  );
}

class _ErrorBanner extends StatelessWidget {
  const _ErrorBanner({required this.message});
  final String message;
  @override
  Widget build(BuildContext context) => Card(
    color: Theme.of(context).colorScheme.errorContainer,
    child: Padding(
      padding: const EdgeInsets.all(14),
      child: Row(
        children: [
          Icon(
            Icons.error_outline,
            color: Theme.of(context).colorScheme.onErrorContainer,
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              message,
              style: TextStyle(
                color: Theme.of(context).colorScheme.onErrorContainer,
              ),
            ),
          ),
        ],
      ),
    ),
  );
}

class _EmptyState extends StatelessWidget {
  const _EmptyState({required this.title, required this.text});
  final String title;
  final String text;
  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(22),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.search_off, color: Theme.of(context).colorScheme.primary),
          const SizedBox(height: 10),
          Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
          const SizedBox(height: 5),
          Text(text),
        ],
      ),
    ),
  );
}

class _ResultHeader extends StatelessWidget {
  const _ResultHeader({required this.query, required this.services});
  final String query;
  final List<SearchService> services;
  @override
  Widget build(BuildContext context) {
    final count = _studyNumbers(services).length;
    final ambiguous = services.any(
      (service) => service.resolutionStatus == 'ambiguous',
    );
    final chosen = services.any(
      (service) => service.selectionMethod == 'user_confirmed',
    );
    final countLabel = chosen
        ? 'Elegido por ti'
        : count == 0
        ? 'Sin coincidencias'
        : ambiguous
        ? '$count posible${count == 1 ? '' : 's'} coincidencia${count == 1 ? '' : 's'}'
        : '$count estudio${count == 1 ? '' : 's'} identificado${count == 1 ? '' : 's'}';
    return Row(
      children: [
        Expanded(
          child: Text(
            'Resultados para “$query”',
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700),
          ),
        ),
        _StatusChip(status: countLabel),
      ],
    );
  }
}

class _StatusChip extends StatelessWidget {
  const _StatusChip({required this.status});
  final String status;
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final tone = _statusTone(status, scheme);
    return Chip(
      label: Text(tone.label),
      visualDensity: VisualDensity.compact,
      backgroundColor: tone.color.withValues(alpha: .16),
      side: BorderSide(color: tone.color.withValues(alpha: .55)),
      labelStyle: TextStyle(
        color: tone.color,
        fontWeight: FontWeight.w700,
        fontSize: 12,
      ),
    );
  }
}

({String label, Color color}) _statusTone(String status, ColorScheme scheme) {
  final confidence = RegExp(r'^(\d+)% match$').firstMatch(status);
  if (confidence != null) {
    return (
      label: '${confidence.group(1)}% coincidencia',
      color: scheme.primary,
    );
  }
  final dark = scheme.brightness == Brightness.dark;
  return switch (status) {
    'exact' => (label: 'Coincidencia exacta', color: scheme.primary),
    'encontrado' => (
      label: 'Encontrado',
      color: dark ? const Color(0xFF86EFAC) : PrueviaColors.success,
    ),
    'resolved' => (
      label: 'Encontrado',
      color: dark ? const Color(0xFF86EFAC) : PrueviaColors.success,
    ),
    'ambiguous' => (
      label: 'Revisión necesaria',
      color: dark ? const Color(0xFFFCD34D) : PrueviaColors.warning,
    ),
    'no_match' => (
      label: 'Sin coincidencia',
      color: dark ? const Color(0xFFFCA5A5) : PrueviaColors.danger,
    ),
    'recomendado' => (label: 'Recomendado', color: scheme.primary),
    'ready' => (label: 'Listo', color: PrueviaColors.success),
    'partial' => (label: 'Parcial', color: PrueviaColors.warning),
    _ => (label: status, color: scheme.outline),
  };
}

String _money(int minor, String currency) =>
    '${currency == 'MXN' ? '\$' : '$currency '}${(minor / 100).toStringAsFixed(2)}';
String _distance(double meters) => meters < 1000
    ? '${meters.round()} m'
    : '${(meters / 1000).toStringAsFixed(1)} km';
String _date(String value) =>
    value.length >= 10 ? value.substring(0, 10) : value;

Future<void> _open(String value) async {
  final uri = Uri.tryParse(value);
  // Source links are untrusted API data. Never hand schemes such as
  // javascript:, file: or custom app deep-links to the operating system, and
  // never open literal internal/reserved hosts from a catalog response.
  if (uri == null ||
      uri.scheme != 'https' ||
      uri.host.isEmpty ||
      uri.userInfo.isNotEmpty ||
      (uri.port != 0 && uri.port != 443) ||
      !_isPublicHost(uri.host) ||
      !_isTrustedSourceHost(uri.host)) {
    return;
  }
  await launchUrl(uri, mode: LaunchMode.externalApplication);
}

const _trustedSourceDomains = <String>{
  'chopo.com.mx',
  'laboratoriosruiz.com',
  'salud-digna.org',
  'emarketingsd.org',
  'inegi.org.mx',
  'familylabs.com.mx',
  'laboratorioasesores.com',
  'labxonaca.com',
  'semindigital.com',
};

bool _isTrustedSourceHost(String host) {
  final value = host.toLowerCase().replaceFirst(RegExp(r'\.$'), '');
  return _trustedSourceDomains.any(
    (domain) => value == domain || value.endsWith('.$domain'),
  );
}

bool _isPublicHost(String host) {
  final value = host.toLowerCase().replaceFirst(RegExp(r'\.$'), '');
  if (value.isEmpty ||
      value == 'localhost' ||
      value.endsWith('.localhost') ||
      value.endsWith('.local') ||
      value.endsWith('.internal') ||
      value.codeUnits.any((unit) => unit > 0x7f)) {
    return false;
  }
  final ipv4 = RegExp(r'^(\d+)\.(\d+)\.(\d+)\.(\d+)$').firstMatch(value);
  if (ipv4 != null) {
    final octets = [
      1,
      2,
      3,
      4,
    ].map((index) => int.tryParse(ipv4.group(index) ?? '') ?? -1).toList();
    if (octets.any((part) => part < 0 || part > 255)) return false;
    final a = octets[0], b = octets[1];
    return a != 0 &&
        a != 10 &&
        a != 127 &&
        a != 169 &&
        !(a == 172 && b >= 16 && b <= 31) &&
        !(a == 192 && b == 168);
  }
  // IPv6 loopback, link-local, unique-local and unspecified addresses.
  final ipv6 = value.startsWith('[') && value.endsWith(']')
      ? value.substring(1, value.length - 1)
      : value;
  if (ipv6 == '::' ||
      ipv6 == '::1' ||
      ipv6.startsWith('fe80:') ||
      ipv6.startsWith('fc') ||
      ipv6.startsWith('fd') ||
      ipv6.contains(':')) {
    return false;
  }
  return true;
}
