import 'dart:async';
import 'dart:math';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:supabase/supabase.dart';
import 'package:file_selector/file_selector.dart';
import 'package:crypto/crypto.dart';
import 'package:qr_flutter/qr_flutter.dart';
import 'api_client.dart';
import 'provider_url_stub.dart'
    if (dart.library.js_interop) 'provider_url_web.dart';

const _providerPrivacyController = String.fromEnvironment(
  'PROVIDER_PRIVACY_CONTROLLER',
);
const _providerPrivacyAddress = String.fromEnvironment(
  'PROVIDER_PRIVACY_ADDRESS',
);
const _providerPrivacyEmail = String.fromEnvironment('PROVIDER_PRIVACY_EMAIL');

const claimLabels = {
  'draft': 'Borrador',
  'pending': 'Solicitud recibida',
  'under_review': 'En revisión',
  'needs_information': 'Necesitamos información',
  'approved': 'Aprobada',
  'rejected': 'No aprobada',
  'cancelled': 'Cancelada',
  'revoked': 'Acceso revocado',
};

/// Restricts Auth/Storage requests to the configured origin, with bounded responses.
class ProviderAuthTransport extends http.BaseClient {
  ProviderAuthTransport(this.origin, {http.Client? client})
    : _client = client ?? http.Client();
  final Uri origin;
  final http.Client _client;
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (request.url.origin != origin.origin) {
      throw const FormatException('Destino no permitido');
    }
    request.followRedirects = false;
    request.maxRedirects = 0;
    final response = await _client
        .send(request)
        .timeout(const Duration(seconds: 20));
    if (response.statusCode >= 300 && response.statusCode < 400) {
      await response.stream.listen((_) {}).cancel();
      throw const FormatException('Redirección no permitida');
    }
    final bytes = <int>[];
    await for (final chunk in response.stream.timeout(
      const Duration(seconds: 20),
    )) {
      if (bytes.length + chunk.length > 256 * 1024) {
        throw const FormatException('Respuesta demasiado grande');
      }
      bytes.addAll(chunk);
    }
    return http.StreamedResponse(
      Stream.value(bytes),
      response.statusCode,
      headers: response.headers,
    );
  }

  @override
  void close() => _client.close();
}

Uri providerAuthOrigin(String value, String allowedHosts) {
  final uri = Uri.tryParse(value);
  if (uri == null ||
      uri.scheme != 'https' ||
      uri.host.isEmpty ||
      uri.userInfo.isNotEmpty ||
      uri.hasQuery ||
      uri.hasFragment ||
      !['', '/'].contains(uri.path) ||
      (uri.port != 0 && uri.port != 443) ||
      !allowedHosts.split(',').map((s) => s.trim()).contains(uri.host)) {
    throw const FormatException('Configura el acceso seguro de proveedores.');
  }
  return uri;
}

class ProviderPortal extends StatefulWidget {
  const ProviderPortal({super.key});
  @override
  State<ProviderPortal> createState() => _ProviderPortalState();
}

class _ProviderPortalState extends State<ProviderPortal>
    with WidgetsBindingObserver {
  final api = PatientApiClient();
  SupabaseClient? client;
  ProviderAuthTransport? transport;
  final email = TextEditingController(),
      password = TextEditingController(),
      otp = TextEditingController(),
      totp = TextEditingController();
  final search = TextEditingController(),
      name = TextEditingController(),
      position = TextEditingController(),
      company = TextEditingController(),
      workEmail = TextEditingController(),
      message = TextEditingController(),
      proposedAmount = TextEditingController(),
      proposedPriceKey = TextEditingController(text: 'default'),
      proposedConditions = TextEditingController(),
      proposedSourceUrl = TextEditingController(),
      proposedReason = TextEditingController(),
      newPassword = TextEditingController(),
      confirmNewPassword = TextEditingController();
  Map<String, dynamic>? info, detail, target, clickMetrics;
  List<dynamic> rows = [],
      targets = [],
      privacy = [],
      memberships = [],
      profiles = [],
      profileChanges = [],
      priceScopes = [],
      priceProposals = [];
  String error = '',
      notice = '',
      factor = '',
      secret = '',
      qr = '',
      scope = 'location',
      method = 'email',
      privacyKind = 'access',
      priceScopeId = '',
      priceType = 'regular',
      priceChannel = 'any';
  bool busy = false, ready = false, accepted = false, passwordRecovery = false;
  int page = 0;
  Timer? timer;
  StreamSubscription<AuthState>? authEvents;
  String? linkApplication, linkCode;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    final values = Uri.splitQueryString(
      Uri.base.fragment.startsWith('application=') ? Uri.base.fragment : '',
    );
    linkApplication = values['application'];
    linkCode = values['code'];
    clearProviderLink();
    unawaited(initialize());
    timer = Timer.periodic(const Duration(seconds: 30), (_) {
      if (mounted && ready && !busy) unawaited(run(refresh));
    });
  }

  @override
  void dispose() {
    timer?.cancel();
    authEvents?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    api.close();
    client?.dispose();
    transport?.close();
    for (final c in [
      email,
      password,
      otp,
      totp,
      search,
      name,
      position,
      company,
      workEmail,
      message,
      proposedAmount,
      proposedPriceKey,
      proposedConditions,
      proposedSourceUrl,
      proposedReason,
      newPassword,
      confirmNewPassword,
    ]) {
      c.dispose();
    }
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && ready && !busy) {
      unawaited(run(refresh));
    }
  }

  Future<void> initialize() async {
    await run(() async {
      info = await api.providerCall('/api/v1/provider-intake');
      const url = String.fromEnvironment('SUPABASE_URL'),
          hosts = String.fromEnvironment('SUPABASE_ALLOWED_HOSTS'),
          key = String.fromEnvironment('SUPABASE_PUBLISHABLE_KEY');
      if (key.isEmpty) {
        throw const FormatException(
          'El acceso de proveedores no está configurado.',
        );
      }
      final uri = providerAuthOrigin(url, hosts);
      transport = ProviderAuthTransport(uri);
      client = SupabaseClient(
        uri.origin,
        key,
        httpClient: transport,
        authOptions: const AuthClientOptions(autoRefreshToken: true),
      );
      authEvents = client!.auth.onAuthStateChange.listen((state) {
        if (state.event == AuthChangeEvent.passwordRecovery && mounted) {
          setState(() => passwordRecovery = true);
        }
      });
    });
  }

  Future<void> run(Future<void> Function() operation) async {
    if (busy) return;
    if (mounted) {
      setState(() {
        busy = true;
        error = '';
      });
    }
    try {
      await operation();
    } catch (e) {
      if (mounted) {
        error = e is PatientApiException
            ? e.message
            : e is FormatException
            ? e.message
            : 'No se pudo completar la acción. Revisa los datos e inténtalo de nuevo.';
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<Map<String, dynamic>> call(
    String suffix, {
    Map<String, dynamic>? data,
  }) async {
    final token = client?.auth.currentSession?.accessToken;
    if (token == null) {
      throw const FormatException('Inicia sesión para continuar.');
    }
    return api.providerCall(
      '/api/v1/provider/applications$suffix',
      token: token,
      data: data,
    );
  }

  Future<void> signIn() async {
    await client!.auth.signInWithPassword(
      email: email.text.trim(),
      password: password.text,
    );
    password.clear();
    await prepareFactor();
  }

  Future<void> sendPasswordRecovery() async {
    final accountEmail = email.text.trim();
    if (accountEmail.isEmpty) {
      throw const FormatException('Escribe el correo de tu cuenta.');
    }
    await client!.auth.resetPasswordForEmail(
      accountEmail,
      redirectTo: Uri.base.origin,
    );
    notice =
        'Si existe una cuenta con ese correo y el correo está habilitado, recibirás un enlace para cambiar tu contraseña.';
  }

  Future<void> finishPasswordRecovery() async {
    if (newPassword.text.length < 12) {
      throw const FormatException(
        'Usa una contraseña de al menos 12 caracteres.',
      );
    }
    if (newPassword.text != confirmNewPassword.text) {
      throw const FormatException('Las contraseñas no coinciden.');
    }
    await client!.auth.updateUser(UserAttributes(password: newPassword.text));
    newPassword.clear();
    confirmNewPassword.clear();
    await client!.auth.signOut();
    passwordRecovery = false;
    ready = false;
    notice = 'Contraseña actualizada. Ya puedes iniciar sesión.';
  }

  Future<void> signUp() async {
    if (info?['enabled'] != true || !accepted) {
      throw const FormatException(
        'Consulta el aviso y espera la apertura del registro.',
      );
    }
    if (password.text.length < 12) {
      throw const FormatException(
        'Usa una contraseña de al menos 12 caracteres.',
      );
    }
    await client!.auth.signUp(
      email: email.text.trim(),
      password: password.text,
    );
    password.clear();
    notice =
        'Revisa tu correo y escribe el código de confirmación. Después podrás iniciar sesión.';
  }

  Future<void> prepareFactor() async {
    final factors = await client!.auth.mfa.listFactors();
    if (factors.totp.isNotEmpty) {
      factor = factors.totp.first.id;
    } else {
      final enrollment = await client!.auth.mfa.enroll(
        factorType: FactorType.totp,
        issuer: 'Pruevia',
      );
      factor = enrollment.id;
      secret = enrollment.totp!.secret;
      qr = enrollment.totp!.qrCode;
      if (qr.startsWith('data:')) {
        final uri = UriData.parse(qr);
        qr = uri.contentAsString();
      }
    }
  }

  Future<void> verifyMfa() async {
    await client!.auth.mfa.challengeAndVerify(
      factorId: factor,
      code: totp.text.trim(),
    );
    totp.clear();
    secret = '';
    qr = '';
    ready = true;
    if (linkApplication != null && linkCode != null) {
      await call('/$linkApplication/verify', data: {'code': linkCode});
      linkCode = null;
      notice =
          'Correo de trabajo comprobado. Tu solicitud seguirá en revisión.';
    }
    await refresh();
  }

  Future<void> refresh() async {
    rows = (await call('?offset=${page * 50}'))['items'] as List;
    if (detail != null) detail = await call('/${detail!['id']}');
    final session = client?.auth.currentSession;
    if (session != null && ready) {
      final token = session.accessToken;
      final results = await Future.wait([
        api.providerCall('/api/v1/provider/memberships', token: token),
        call('/profiles'),
        call('/changes'),
        api.providerCall('/api/v1/provider/price-scopes', token: token),
        api.providerCall('/api/v1/provider/price-proposals', token: token),
      ]);
      memberships = results[0]['items'] as List? ?? [];
      profiles = results[1]['items'] as List? ?? [];
      profileChanges = results[2]['items'] as List? ?? [];
      priceScopes = results[3]['items'] as List? ?? [];
      priceProposals = results[4]['items'] as List? ?? [];
      await refreshClickMetrics();
    }
  }

  Future<void> submitPriceProposal() async {
    if (priceScopeId.isEmpty) {
      throw const FormatException('Elige un servicio y alcance autorizado.');
    }
    final amountText = proposedAmount.text.trim().replaceAll(',', '.');
    final amountMatch = RegExp(
      r'^(\d{1,8})(?:\.(\d{1,2}))?$',
    ).firstMatch(amountText);
    if (amountMatch == null) {
      throw const FormatException(
        'Escribe un precio positivo, con hasta dos decimales.',
      );
    }
    final whole = int.parse(amountMatch.group(1)!);
    final fraction = (amountMatch.group(2) ?? '').padRight(2, '0');
    final amountMinor =
        whole * 100 + (fraction.isEmpty ? 0 : int.parse(fraction));
    if (amountMinor <= 0) {
      throw const FormatException('El precio debe ser mayor que cero.');
    }
    final submitted = await api.providerCall(
      '/api/v1/provider/price-proposals',
      token: client!.auth.currentSession!.accessToken,
      data: {
        'offer_scope_id': priceScopeId,
        'price_type': priceType,
        'channel': priceChannel,
        'price_key': proposedPriceKey.text.trim().isEmpty
            ? 'default'
            : proposedPriceKey.text.trim(),
        'amount_minor': amountMinor,
        'currency': 'MXN',
        'conditions': proposedConditions.text.trim().isEmpty
            ? <String, dynamic>{}
            : {'description': proposedConditions.text.trim()},
        'source_url': proposedSourceUrl.text.trim().isEmpty
            ? null
            : proposedSourceUrl.text.trim(),
        'reason': proposedReason.text.trim(),
      },
    );
    proposedAmount.clear();
    proposedConditions.clear();
    proposedSourceUrl.clear();
    proposedReason.clear();
    await refresh();
    notice =
        'Propuesta enviada (${submitted['id']}). La tarifa sólo cambiará si se aprueba.';
  }

  String _priceTypeLabel(Object? value) =>
      const {
        'regular': 'Regular',
        'online': 'En línea',
        'promo': 'Promoción',
        'member': 'Membresía',
        'cash': 'Efectivo',
        'from': 'Desde',
        'insurance': 'Seguro',
        'other': 'Otra',
      }[value] ??
      'Tarifa';

  String _priceChannelLabel(Object? value) =>
      const {
        'any': 'Cualquier canal',
        'web': 'En línea',
        'in_person': 'En sucursal',
        'app': 'Aplicación',
        'phone': 'Teléfono',
        'whatsapp': 'WhatsApp',
        'partner': 'Socio',
      }[value] ??
      'Canal';

  Future<void> acceptMembership(String id) async {
    await api.providerCall(
      '/api/v1/provider/memberships/$id/accept',
      token: client!.auth.currentSession!.accessToken,
      data: const {},
    );
    await refresh();
    notice = 'Acceso activado.';
  }

  Future<void> requestProfileChange(Map<String, dynamic> profile) async {
    final fields = <String, String>{
      'name': 'Nombre de la sucursal',
      'address_line_1': 'Dirección',
      'locality_text': 'Colonia o localidad',
      'postal_code': 'Código postal',
      'phone': 'Teléfono',
      'whatsapp': 'WhatsApp',
      'email': 'Correo público',
      'website_url': 'Sitio web',
    };
    final controllers = <String, TextEditingController>{
      for (final key in fields.keys)
        key: TextEditingController(text: profile[key]?.toString() ?? ''),
    };
    try {
      final changes = await showDialog<Map<String, String>>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: Text('Solicitar corrección · ${profile['name']}'),
          content: SizedBox(
            width: 520,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text('Los cambios se revisan antes de publicarse.'),
                  ...fields.entries.map(
                    (entry) => Padding(
                      padding: const EdgeInsets.only(top: 10),
                      child: TextField(
                        controller: controllers[entry.key],
                        maxLength: 500,
                        decoration: InputDecoration(
                          labelText: entry.value,
                          counterText: '',
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: const Text('Volver'),
            ),
            FilledButton(
              onPressed: () {
                final proposed = <String, String>{};
                for (final key in fields.keys) {
                  final value = controllers[key]!.text.trim();
                  if (value != (profile[key]?.toString() ?? '').trim()) {
                    proposed[key] = value;
                  }
                }
                Navigator.pop(dialogContext, proposed);
              },
              child: const Text('Enviar a revisión'),
            ),
          ],
        ),
      );
      if (changes == null) return;
      if (changes.isEmpty) {
        throw const FormatException('No cambiaste ningún dato.');
      }
      await api.providerCall(
        '/api/v1/provider/locations/${profile['id']}/profile',
        token: client!.auth.currentSession!.accessToken,
        method: 'PATCH',
        data: {'claim_id': profile['claim_id'], 'changes': changes},
      );
      await refresh();
      notice = 'Corrección enviada. Se publicará sólo después de revisarla.';
    } finally {
      for (final controller in controllers.values) {
        controller.dispose();
      }
    }
  }

  Future<void> refreshClickMetrics() async {
    final session = client?.auth.currentSession;
    if (session == null || !ready) return;
    try {
      clickMetrics = await api.providerCall(
        '/api/v1/provider/analytics/clicks?days=30',
        token: session.accessToken,
      );
    } on Object {
      // A candidate without an approved membership cannot see commercial
      // metrics yet. Keep the application workflow usable and fail closed.
      clickMetrics = null;
    }
  }

  Widget clickDashboard() {
    final metrics = clickMetrics;
    if (metrics == null) return const SizedBox.shrink();
    final summary = Map<String, dynamic>.from(
      metrics['summary'] as Map? ?? const {},
    );
    final services = (metrics['by_service'] as List? ?? const []).take(5);
    final locations = (metrics['by_location'] as List? ?? const []).take(5);
    Widget metric(String label, Object? value, IconData icon) => SizedBox(
      width: 180,
      child: Card(
        color: Theme.of(context).colorScheme.primaryContainer,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(icon),
              const SizedBox(height: 8),
              Text(
                '${value ?? 0}',
                style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                  fontWeight: FontWeight.w900,
                ),
              ),
              Text(label),
            ],
          ),
        ),
      ),
    );
    Widget ranking(
      String title,
      Iterable<dynamic> entries,
      String nameKey,
    ) => Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: const TextStyle(fontWeight: FontWeight.w800)),
            const SizedBox(height: 8),
            if (entries.isEmpty) const Text('Todavía no hay clics.'),
            ...entries.map(
              (item) => ListTile(
                dense: true,
                contentPadding: EdgeInsets.zero,
                title: Text('${item[nameKey]}'),
                subtitle: nameKey == 'service_name'
                    ? Text(
                        '${item['location_name'] ?? item['provider_name'] ?? ''}',
                      )
                    : null,
                trailing: Text(
                  '${item['clicks'] ?? 0}',
                  style: const TextStyle(fontWeight: FontWeight.w900),
                ),
              ),
            ),
          ],
        ),
      ),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Divider(height: 36),
        Text(
          'Interés en tus estudios',
          style: Theme.of(
            context,
          ).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w900),
        ),
        const Text(
          'Últimos 30 días · datos agregados de tu marca o sucursal autorizada. No mostramos búsquedas, recetas ni datos personales.',
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            metric('Clics totales', summary['total_clicks'], Icons.ads_click),
            metric(
              'Visitantes aproximados',
              summary['unique_visitors'],
              Icons.people_outline,
            ),
            metric(
              'Intentos de agenda',
              summary['booking_clicks'],
              Icons.calendar_month_outlined,
            ),
          ],
        ),
        const SizedBox(height: 10),
        LayoutBuilder(
          builder: (context, constraints) {
            final cards = [
              ranking('Estudios con más clics', services, 'service_name'),
              ranking('Sucursales con más clics', locations, 'location_name'),
            ];
            if (constraints.maxWidth < 680) {
              return Column(children: cards);
            }
            return Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(child: cards[0]),
                const SizedBox(width: 10),
                Expanded(child: cards[1]),
              ],
            );
          },
        ),
      ],
    );
  }

  Future<void> open(String id) async {
    detail = await call('/$id');
    message.clear();
    name.text = detail!['name'];
    position.text = detail!['position'];
    company.text = detail!['organization_name'];
    workEmail.text = detail!['work_email'];
  }

  Future<void> create() async {
    if (target == null || !accepted) {
      throw const FormatException(
        'Selecciona el perfil y confirma tu autorización.',
      );
    }
    final result = await call(
      '',
      data: {
        'brand_id': target!['brand_id'],
        'location_id': scope == 'location' ? target!['location_id'] : null,
        'scope': scope,
        'name': name.text.trim(),
        'position': position.text.trim(),
        'organization_name': company.text.trim(),
        'work_email': workEmail.text.trim(),
        'method': method,
        'notice_version': info!['notice_version'],
        'authorized': true,
      },
    );
    await open(result['id'] as String);
    target = null;
    await refresh();
    notice = 'Borrador guardado. Revisa los datos y envía tu solicitud.';
  }

  Future<void> action(String action) async {
    await call(
      '/${detail!['id']}/$action',
      data: {'revision': detail!['revision'], 'message': message.text},
    );
    await refresh();
    message.clear();
    notice = 'Solicitud actualizada.';
  }

  Future<void> upload() async {
    final claim = detail?['legacy_claim_id'];
    if (claim == null) {
      throw const FormatException(
        'Primero revisaremos los datos del negocio para habilitar su expediente documental.',
      );
    }
    if (info?['documents_enabled'] != true) {
      throw const FormatException(
        'La recepción de documentos aún no está habilitada.',
      );
    }
    final file = await openFile(
      acceptedTypeGroups: [
        const XTypeGroup(
          label: 'Documento',
          extensions: ['pdf', 'png', 'jpg', 'jpeg'],
        ),
      ],
    );
    if (file == null) return;
    if (await file.length() > 10 * 1024 * 1024) {
      throw const FormatException('El archivo debe pesar hasta 10 MB.');
    }
    final bytes = await file.readAsBytes();
    if (bytes.isEmpty || bytes.length > 10 * 1024 * 1024) {
      throw const FormatException('Archivo vacío o demasiado grande.');
    }
    final extension = file.name.split('.').last.toLowerCase();
    if (!['pdf', 'png', 'jpg', 'jpeg'].contains(extension)) {
      throw const FormatException('Usa PDF, PNG o JPEG.');
    }
    final random = Random.secure();
    final hex = List.generate(
      16,
      (_) => random.nextInt(256).toRadixString(16).padLeft(2, '0'),
    ).join();
    final uuid =
        '${hex.substring(0, 8)}-${hex.substring(8, 12)}-${hex.substring(12, 16)}-${hex.substring(16, 20)}-${hex.substring(20)}';
    final path = '$claim/$uuid.$extension';
    await client!.storage
        .from('provider-claims')
        .uploadBinary(
          path,
          bytes,
          fileOptions: FileOptions(
            contentType: extension == 'pdf'
                ? 'application/pdf'
                : extension == 'png'
                ? 'image/png'
                : 'image/jpeg',
            upsert: false,
          ),
        );
    await api.providerCall(
      '/api/v1/provider/claims/$claim/documents',
      token: client!.auth.currentSession!.accessToken,
      data: {
        'document_type': 'other',
        'object_key': 'provider-claims/$path',
        'sha256': sha256.convert(bytes).toString(),
      },
    );
    notice = 'Documento recibido. Comprobaremos el archivo antes de revisarlo.';
    await refresh();
  }

  Widget field(
    String label,
    TextEditingController controller, {
    bool obscure = false,
    int max = 240,
  }) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 8),
    child: TextField(
      controller: controller,
      obscureText: obscure,
      maxLength: max,
      decoration: InputDecoration(labelText: label, counterText: ''),
    ),
  );
  Widget button(String text, Future<void> Function() task) => Padding(
    padding: const EdgeInsets.all(4),
    child: FilledButton(
      onPressed: busy ? null : () => run(task),
      child: Text(text),
    ),
  );
  String privacyValue(String key, String fallback) {
    final current = info?[key]?.toString().trim() ?? '';
    if (current.isNotEmpty) return current;
    return fallback.trim().isNotEmpty
        ? fallback.trim()
        : 'Pendiente de definir';
  }

  Widget privacyNotice() => ExpansionTile(
    title: const Text('Aviso de privacidad de proveedores'),
    children: [
      Padding(
        padding: const EdgeInsets.all(16),
        child: Text(
          'Responsable: ${privacyValue('controller_name', _providerPrivacyController)}. Domicilio: ${privacyValue('controller_address', _providerPrivacyAddress)}. Contacto: ${privacyValue('privacy_email', _providerPrivacyEmail)}.\n\n'
          'Usamos tus datos de cuenta, nombre, cargo, organización, correo y evidencia para verificar tu representación, gestionar accesos, atender solicitudes y prevenir abuso. Los datos del representante y sus documentos son privados; los datos comerciales que propongas sólo se publican después de revisión.\n\n'
          'Utilizamos proveedores de alojamiento y correo para prestar el servicio. No vendemos tus documentos ni los usamos para publicidad o entrenamiento de IA. Solicitamos únicamente evidencia necesaria; oculta datos ajenos al trámite y no adjuntes información de pacientes.\n\n'
          'Puedes solicitar acceso, rectificación, cancelación, oposición y revocación del consentimiento desde tu cuenta o mediante el contacto indicado. La cancelación puede requerir bloqueo por obligaciones legales. Los plazos de conservación y los encargados del tratamiento deben quedar publicados en el aviso integral antes de abrir este registro.\n\n'
          'Versión: ${info?['notice_version'] ?? 'Sin publicar'}. Los cambios se comunicarán aquí y, si afectan el tratamiento, mediante tu correo.',
        ),
      ),
    ],
  );

  Widget providerOperations() => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Mis accesos',
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: 6),
              const Text(
                'Los permisos se limitan a la organización, marca o sucursal aprobada.',
              ),
              if (memberships.isEmpty)
                const Padding(
                  padding: EdgeInsets.only(top: 10),
                  child: Text(
                    'No hay accesos activos o invitaciones pendientes.',
                  ),
                ),
              ...memberships.map((membership) {
                final status = membership['status']?.toString() ?? '';
                const roleLabels = {
                  'organization_owner': 'Propietario de la organización',
                  'organization_admin': 'Administrador de la organización',
                  'brand_admin': 'Administrador de la marca',
                  'location_manager': 'Responsable de sucursal',
                  'editor': 'Editor',
                  'read_only': 'Sólo consulta',
                };
                final scopeName =
                    membership['provider_location_name'] ??
                    membership['provider_name'] ??
                    membership['organization_name'] ??
                    'Proveedor';
                return ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text('$scopeName'),
                  subtitle: Text(
                    '${roleLabels[membership['role']] ?? 'Acceso'} · ${status == 'invited'
                        ? 'Invitación pendiente'
                        : status == 'active'
                        ? 'Activo'
                        : status}',
                  ),
                  trailing: status == 'invited'
                      ? TextButton(
                          onPressed: busy
                              ? null
                              : () => run(
                                  () => acceptMembership(
                                    membership['membership_id'].toString(),
                                  ),
                                ),
                          child: const Text('Aceptar acceso'),
                        )
                      : null,
                );
              }),
            ],
          ),
        ),
      ),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Perfiles autorizados',
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: 6),
              const Text(
                'Puedes solicitar correcciones de contacto y dirección. El equipo las revisa antes de publicarlas.',
              ),
              if (profiles.isEmpty)
                const Padding(
                  padding: EdgeInsets.only(top: 10),
                  child: Text(
                    'Cuando aprueben un perfil para tu cuenta, aparecerá aquí.',
                  ),
                ),
              ...profiles.map(
                (profile) => ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(profile['name']?.toString() ?? 'Sucursal'),
                  subtitle: Text(
                    [
                          profile['address_line_1'],
                          profile['phone'],
                          profile['email'],
                        ]
                        .where(
                          (value) =>
                              value != null &&
                              value.toString().trim().isNotEmpty,
                        )
                        .join(' · '),
                  ),
                  trailing: OutlinedButton(
                    onPressed: busy
                        ? null
                        : () => run(
                            () => requestProfileChange(
                              Map<String, dynamic>.from(profile),
                            ),
                          ),
                    child: const Text('Solicitar corrección'),
                  ),
                ),
              ),
              if (profileChanges.isNotEmpty) ...[
                const Divider(),
                const Text(
                  'Correcciones enviadas',
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
                ...profileChanges
                    .take(10)
                    .map(
                      (change) => ListTile(
                        dense: true,
                        contentPadding: EdgeInsets.zero,
                        title: Text(
                          '${_profileChangeSummary(change['changes'])} · ${change['status'] == 'pending'
                              ? 'En revisión'
                              : change['status'] == 'approved'
                              ? 'Aprobada'
                              : change['status'] == 'rejected'
                              ? 'No aprobada'
                              : change['status']}',
                        ),
                        subtitle: Text(
                          change['review_reason']?.toString().isNotEmpty == true
                              ? change['review_reason'].toString()
                              : '${change['created_at'] ?? ''}',
                        ),
                      ),
                    ),
              ],
            ],
          ),
        ),
      ),
      priceProposalOperations(),
    ],
  );

  Widget priceProposalOperations() => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Proponer una tarifa',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: 6),
          const Text(
            'Elige una oferta existente de tu alcance autorizado. El precio sólo se publica después de la revisión de Pruevia.',
          ),
          if (priceScopes.isEmpty)
            const Padding(
              padding: EdgeInsets.only(top: 10),
              child: Text('No hay ofertas autorizadas para actualizar.'),
            )
          else ...[
            DropdownButtonFormField<String>(
              initialValue:
                  priceScopes.any(
                    (scope) => scope['offer_scope_id'] == priceScopeId,
                  )
                  ? priceScopeId
                  : null,
              decoration: const InputDecoration(
                labelText: 'Servicio y alcance',
              ),
              items: priceScopes.map((scope) {
                final label =
                    [
                          scope['service_name'],
                          scope['provider_name'],
                          scope['provider_location_name'],
                        ]
                        .where(
                          (part) =>
                              part != null && part.toString().trim().isNotEmpty,
                        )
                        .join(' · ');
                return DropdownMenuItem<String>(
                  value: scope['offer_scope_id'].toString(),
                  child: Text(
                    label,
                    overflow: TextOverflow.ellipsis,
                    maxLines: 1,
                  ),
                );
              }).toList(),
              onChanged: (value) => setState(() => priceScopeId = value ?? ''),
            ),
            Builder(
              builder: (context) {
                if (priceScopeId.isEmpty) return const SizedBox.shrink();
                final selectedScope = priceScopes
                    .cast<Map<String, dynamic>>()
                    .firstWhere(
                      (scope) => scope['offer_scope_id'] == priceScopeId,
                      orElse: () => <String, dynamic>{},
                    );
                final currentPrices =
                    selectedScope['current_prices'] as List? ?? const [];
                if (currentPrices.isEmpty) {
                  return const Padding(
                    padding: EdgeInsets.only(top: 6),
                    child: Text(
                      'Esta oferta no tiene una tarifa actual publicada.',
                    ),
                  );
                }
                return Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text(
                    'Tarifas actuales: ${currentPrices.map((price) => '${_priceTypeLabel(price['price_type'])} / ${_priceChannelLabel(price['channel'])}: ${(price['amount_minor'] as num) / 100} ${price['currency']}').join(' · ')}',
                  ),
                );
              },
            ),
            LayoutBuilder(
              builder: (context, constraints) => Wrap(
                spacing: 12,
                runSpacing: 8,
                children: [
                  SizedBox(
                    width: constraints.maxWidth < 540
                        ? constraints.maxWidth
                        : 250,
                    child: DropdownButtonFormField<String>(
                      initialValue: priceType,
                      decoration: const InputDecoration(
                        labelText: 'Tipo de tarifa',
                      ),
                      items: const [
                        DropdownMenuItem(
                          value: 'regular',
                          child: Text('Regular'),
                        ),
                        DropdownMenuItem(
                          value: 'online',
                          child: Text('En línea'),
                        ),
                        DropdownMenuItem(
                          value: 'promo',
                          child: Text('Promoción'),
                        ),
                        DropdownMenuItem(
                          value: 'member',
                          child: Text('Membresía'),
                        ),
                        DropdownMenuItem(
                          value: 'cash',
                          child: Text('Efectivo'),
                        ),
                        DropdownMenuItem(value: 'from', child: Text('Desde')),
                        DropdownMenuItem(
                          value: 'insurance',
                          child: Text('Seguro'),
                        ),
                        DropdownMenuItem(value: 'other', child: Text('Otra')),
                      ],
                      onChanged: (value) =>
                          setState(() => priceType = value ?? 'regular'),
                    ),
                  ),
                  SizedBox(
                    width: constraints.maxWidth < 540
                        ? constraints.maxWidth
                        : 250,
                    child: DropdownButtonFormField<String>(
                      initialValue: priceChannel,
                      decoration: const InputDecoration(labelText: 'Canal'),
                      items: const [
                        DropdownMenuItem(
                          value: 'any',
                          child: Text('Cualquier canal'),
                        ),
                        DropdownMenuItem(value: 'web', child: Text('En línea')),
                        DropdownMenuItem(
                          value: 'in_person',
                          child: Text('En sucursal'),
                        ),
                        DropdownMenuItem(
                          value: 'app',
                          child: Text('Aplicación'),
                        ),
                        DropdownMenuItem(
                          value: 'phone',
                          child: Text('Teléfono'),
                        ),
                        DropdownMenuItem(
                          value: 'whatsapp',
                          child: Text('WhatsApp'),
                        ),
                        DropdownMenuItem(
                          value: 'partner',
                          child: Text('Socio'),
                        ),
                      ],
                      onChanged: (value) =>
                          setState(() => priceChannel = value ?? 'any'),
                    ),
                  ),
                ],
              ),
            ),
            field('Precio en MXN', proposedAmount, max: 12),
            field(
              'Clave para distinguir esta tarifa',
              proposedPriceKey,
              max: 100,
            ),
            field(
              'Condiciones (membresía, horario, etc.)',
              proposedConditions,
              max: 1000,
            ),
            field(
              'Liga pública de respaldo (opcional)',
              proposedSourceUrl,
              max: 1000,
            ),
            field('Motivo o contexto', proposedReason, max: 1500),
            button('Enviar para revisión', submitPriceProposal),
          ],
          if (priceProposals.isNotEmpty) ...[
            const Divider(),
            const Text(
              'Mis propuestas',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            ...priceProposals
                .take(20)
                .map(
                  (proposal) => ListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(
                      '${proposal['service_name']} · ${_priceTypeLabel(proposal['price_type'])} · ${proposal['status'] == 'pending'
                          ? 'En revisión'
                          : proposal['status'] == 'approved'
                          ? 'Aprobada'
                          : 'No aprobada'}',
                    ),
                    subtitle: Text(
                      '${proposal['provider_location_name'] ?? proposal['provider_name']} · ${(proposal['amount_minor'] as num) / 100} ${proposal['currency']}${proposal['review_reason'] == null ? '' : ' · ${proposal['review_reason']}'}',
                    ),
                  ),
                ),
          ],
        ],
      ),
    ),
  );

  String _profileChangeSummary(Object? value) {
    if (value is! Map) return 'Datos de sucursal';
    const labels = {
      'name': 'nombre',
      'address_line_1': 'dirección',
      'address_line_2': 'complemento de dirección',
      'locality_text': 'localidad',
      'postal_code': 'código postal',
      'phone': 'teléfono',
      'whatsapp': 'WhatsApp',
      'email': 'correo público',
      'website_url': 'sitio web',
    };
    return value.keys.map((key) => labels[key] ?? 'dato').join(', ');
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Pruevia · Proveedores')),
    body: Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 840),
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            if (busy) const LinearProgressIndicator(),
            if (error.isNotEmpty)
              Text(
                error,
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
            if (notice.isNotEmpty) Text(notice),
            if (client?.auth.currentSession == null) ...[
              const Text(
                'Administra el perfil de tu negocio',
                style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
              ),
              if (info?['enabled'] != true)
                const Text(
                  'El registro todavía no está abierto. Podrás enviar tu solicitud cuando esté disponible.',
                ),
              privacyNotice(),
              field('Correo de tu cuenta', email),
              field('Contraseña', password, obscure: true),
              CheckboxListTile(
                value: accepted,
                onChanged: (v) => setState(() => accepted = v ?? false),
                title: const Text(
                  'Leí el aviso de privacidad y autorizo el tratamiento necesario para mi solicitud.',
                ),
              ),
              if (client != null)
                Wrap(
                  children: [
                    button('Iniciar sesión', signIn),
                    button('Recuperar contraseña', sendPasswordRecovery),
                    if (info?['enabled'] == true)
                      button('Crear cuenta', signUp),
                  ],
                ),
              if (client != null)
                ExpansionTile(
                  title: const Text('Confirmar mi correo'),
                  children: [
                    field('Código recibido', otp),
                    button('Confirmar correo', () async {
                      await client!.auth.verifyOTP(
                        email: email.text.trim(),
                        token: otp.text.trim(),
                        type: OtpType.signup,
                      );
                      otp.clear();
                      await prepareFactor();
                    }),
                    button('Reenviar confirmación', () async {
                      await client!.auth.resend(
                        type: OtpType.signup,
                        email: email.text.trim(),
                      );
                      notice = 'Revisa tu correo.';
                    }),
                  ],
                ),
            ] else if (passwordRecovery) ...[
              const Text(
                'Restablece tu contraseña',
                style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
              ),
              const Text(
                'Elige una contraseña nueva. Después inicia sesión y confirma tu segundo factor.',
              ),
              field(
                'Nueva contraseña (12 caracteres o más)',
                newPassword,
                obscure: true,
                max: 128,
              ),
              field(
                'Confirma la nueva contraseña',
                confirmNewPassword,
                obscure: true,
                max: 128,
              ),
              button('Guardar contraseña', finishPasswordRecovery),
            ] else if (!ready) ...[
              const Text(
                'Confirma tu identidad',
                style: TextStyle(fontSize: 26),
              ),
              const Text(
                'Usa un código de seis dígitos de tu aplicación autenticadora.',
              ),
              if (qr.isNotEmpty)
                QrImageView(data: qr, size: 220, backgroundColor: Colors.white),
              if (secret.isNotEmpty)
                ExpansionTile(
                  title: const Text('Usar clave manual'),
                  children: [SelectableText(secret)],
                ),
              field('Código del autenticador', totp, max: 6),
              button('Entrar', verifyMfa),
            ] else ...[
              clickDashboard(),
              providerOperations(),
              const Text(
                'Mis solicitudes',
                style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
              ),
              button('Actualizar', refresh),
              if (rows.isEmpty) const Text('Todavía no tienes solicitudes.'),
              ...rows.map(
                (r) => Card(
                  child: ListTile(
                    title: Text(
                      '${r['provider_name']} · ${r['location_name'] ?? 'Toda la marca'}',
                    ),
                    subtitle: Text(claimLabels[r['status']] ?? r['status']),
                    onTap: busy ? null : () => run(() => open(r['id'])),
                  ),
                ),
              ),
              Wrap(
                children: [
                  if (page > 0)
                    button('Anterior', () async {
                      page--;
                      await refresh();
                    }),
                  if (rows.length == 50)
                    button('Siguiente', () async {
                      page++;
                      await refresh();
                    }),
                ],
              ),
              if (detail != null) ...[
                const Divider(),
                Text(
                  claimLabels[detail!['status']] ?? '',
                  style: const TextStyle(fontSize: 22),
                ),
                SelectableText('Folio: ${detail!['id']}'),
                Text(
                  '${detail!['organization_name']} · ${detail!['scope'] == 'brand' ? 'Toda la marca' : 'Esta sucursal'}',
                ),
                const Text(
                  'Puedes cerrar esta pantalla. Conservaremos tu solicitud y te avisaremos por correo cuando haya novedades.',
                ),
                if (['draft', 'needs_information'].contains(detail!['status']))
                  ExpansionTile(
                    title: const Text('Corregir mis datos'),
                    children: [
                      field('Nombre', name),
                      field('Cargo', position),
                      field('Empresa', company),
                      field('Correo de trabajo', workEmail),
                      button('Guardar correcciones', () async {
                        await call(
                          '/${detail!['id']}/save',
                          data: {
                            'revision': detail!['revision'],
                            'name': name.text,
                            'position': position.text,
                            'organization_name': company.text,
                            'work_email': workEmail.text,
                          },
                        );
                        await refresh();
                      }),
                    ],
                  ),
                if (detail!['status'] == 'draft')
                  button('Enviar solicitud', () => action('submit')),
                if ([
                  'needs_information',
                  'rejected',
                ].contains(detail!['status'])) ...[
                  field('Respuesta o nueva evidencia', message, max: 2000),
                  button('Enviar para revisión', () => action('submit')),
                ],
                if ([
                  'pending',
                  'under_review',
                  'needs_information',
                ].contains(detail!['status'])) ...[
                  Text(
                    detail!['contact_confirmed_at'] != null
                        ? 'Correo de trabajo comprobado.'
                        : 'Revisaremos el contacto oficial antes de enviar la comprobación.',
                  ),
                  if (detail!['contact_reviewed'] == true &&
                      detail!['contact_confirmed_at'] == null)
                    button(
                      'Reenviar comprobación',
                      () => action('send_verification'),
                    ),
                  button('Adjuntar evidencia alternativa', upload),
                ],
                if (detail!['status'] == 'approved')
                  const Text(
                    'Tu acceso está aprobado. Sólo puedes gestionar los perfiles comprendidos en la autorización.',
                  ),
                ...((detail!['documents'] ?? []) as List).map(
                  (d) => ListTile(
                    title: Text('Documento: ${d['type']}'),
                    subtitle: Text('${d['scan_status']} · ${d['status']}'),
                  ),
                ),
                const Text(
                  'Historial',
                  style: TextStyle(fontWeight: FontWeight.bold),
                ),
                ...((detail!['events'] ?? []) as List).map(
                  (e) => ListTile(
                    title: Text(
                      e['message'].toString().isEmpty
                          ? 'Solicitud actualizada'
                          : e['message'],
                    ),
                    subtitle: Text(e['created_at']),
                  ),
                ),
                if ([
                  'draft',
                  'pending',
                  'under_review',
                  'needs_information',
                ].contains(detail!['status']))
                  button('Cancelar solicitud', () async {
                    final confirmed = await showDialog<bool>(
                      context: context,
                      builder: (ctx) => AlertDialog(
                        title: const Text('¿Cancelar esta solicitud?'),
                        actions: [
                          TextButton(
                            onPressed: () => Navigator.pop(ctx, false),
                            child: const Text('Volver'),
                          ),
                          TextButton(
                            onPressed: () => Navigator.pop(ctx, true),
                            child: const Text('Cancelar solicitud'),
                          ),
                        ],
                      ),
                    );
                    if (confirmed == true) await action('cancel');
                  }),
              ],
              if (info?['enabled'] == true)
                ExpansionTile(
                  title: const Text('Solicitar otro perfil'),
                  children: [
                    field('Busca tu negocio o sucursal', search),
                    button('Buscar', () async {
                      targets = (await call(
                        '/targets?q=${Uri.encodeComponent(search.text)}',
                      ))['items'];
                    }),
                    ...targets.map(
                      (t) => ListTile(
                        selected:
                            target?['brand_id'] == t['brand_id'] &&
                            target?['location_id'] == t['location_id'],
                        onTap: () => setState(
                          () => target = Map<String, dynamic>.from(t),
                        ),
                        title: Text(
                          '${t['provider_name']} · ${t['location_name'] ?? 'Marca'}',
                        ),
                      ),
                    ),
                    SegmentedButton<String>(
                      segments: const [
                        ButtonSegment(
                          value: 'location',
                          label: Text('Esta sucursal'),
                        ),
                        ButtonSegment(
                          value: 'brand',
                          label: Text('Toda la marca'),
                        ),
                      ],
                      selected: {scope},
                      onSelectionChanged: (v) =>
                          setState(() => scope = v.first),
                    ),
                    field('Tu nombre', name, max: 160),
                    field('Cargo o función', position, max: 160),
                    field('Nombre legal de la empresa', company),
                    field('Correo de trabajo', workEmail, max: 254),
                    SegmentedButton<String>(
                      segments: const [
                        ButtonSegment(
                          value: 'email',
                          label: Text('Correo corporativo'),
                        ),
                        ButtonSegment(
                          value: 'documents',
                          label: Text('Documentos'),
                        ),
                      ],
                      selected: {method},
                      onSelectionChanged: (v) =>
                          setState(() => method = v.first),
                    ),
                    privacyNotice(),
                    CheckboxListTile(
                      value: accepted,
                      onChanged: (v) => setState(() => accepted = v ?? false),
                      title: const Text(
                        'Represento a este negocio y autorizo el tratamiento necesario de mis datos.',
                      ),
                    ),
                    button('Guardar solicitud', create),
                  ],
                ),
              ExpansionTile(
                title: const Text('Mis datos y privacidad'),
                onExpansionChanged: (open) {
                  if (open) {
                    run(() async {
                      privacy = (await call('/privacy_list'))['items'];
                    });
                  }
                },
                children: [
                  privacyNotice(),
                  DropdownButton<String>(
                    value: privacyKind,
                    items: const [
                      DropdownMenuItem(
                        value: 'access',
                        child: Text('Acceso a mis datos'),
                      ),
                      DropdownMenuItem(
                        value: 'rectification',
                        child: Text('Corregir mis datos'),
                      ),
                      DropdownMenuItem(
                        value: 'cancellation',
                        child: Text('Cancelar mis datos'),
                      ),
                      DropdownMenuItem(
                        value: 'opposition',
                        child: Text('Oponerme al tratamiento'),
                      ),
                      DropdownMenuItem(
                        value: 'withdrawal',
                        child: Text('Revocar consentimiento'),
                      ),
                    ],
                    onChanged: (v) => setState(() => privacyKind = v!),
                  ),
                  field('Explica tu solicitud', message, max: 2000),
                  button('Enviar solicitud de privacidad', () async {
                    await call(
                      '/privacy_request',
                      data: {'kind': privacyKind, 'message': message.text},
                    );
                    message.clear();
                    privacy = (await call('/privacy_list'))['items'];
                  }),
                  ...privacy.map(
                    (p) => ListTile(
                      title: Text('${p['kind']} · ${p['status']}'),
                      subtitle: Text(p['response'] ?? 'Solicitud recibida'),
                    ),
                  ),
                ],
              ),
            ],
            if (client?.auth.currentSession != null)
              button('Cerrar sesión', () async {
                await client!.auth.signOut();
                ready = false;
                rows = [];
                detail = null;
                privacy = [];
                secret = '';
                qr = '';
                factor = '';
                message.clear();
                notice = 'Sesión cerrada.';
              }),
          ],
        ),
      ),
    ),
  );
}
