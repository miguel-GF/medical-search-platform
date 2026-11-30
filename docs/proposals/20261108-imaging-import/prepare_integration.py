"""Build isolated SQL/Worker diffs from the captured function and worktree bases.

No remote connection, activation or SQL execution. Clinical D-006 approval and a
complete evaluation/recovery package are required separately.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replace_once(source: str, old: str, new: str) -> str:
    eol = '\r\n' if '\r\n' in source else '\n'
    old, new = old.replace('\n', eol), new.replace('\n', eol)
    if source.count(old) != 1:
        raise ValueError('Worktree base changed; inspect the exact patch anchor')
    return source.replace(old, new, 1)


def guard(row: dict) -> str:
    types = ','.join(arg.strip().split(' ', 1)[1] for arg in row['arguments'].split(','))
    signature = row['schema'] + '.' + row['proname'] + '(' + types + ')'
    quote = lambda value: "'" + value.replace("'", "''") + "'"
    return f"""do $$ begin
 if md5(pg_get_functiondef({quote(signature)}::regprocedure))<>{quote(row['definition_md5'])}
 or not exists(select 1 from pg_proc p where p.oid={quote(signature)}::regprocedure
  and pg_get_userbyid(p.proowner)={quote(row['owner'])}
  and p.proacl::text is not distinct from {quote(row['acl'])}
  and to_jsonb(p.proconfig)={quote(json.dumps(row['proconfig']))}::jsonb)
 then raise exception 'Reviewed function base or permissions changed'; end if;
end $$;
"""


def build(output: Path, snapshot: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    with (output / 'started.json').open('x', encoding='utf-8') as handle:
        json.dump({'proposal_only': True, 'sql_executed': False}, handle)
    functions = json.loads(snapshot.read_text(encoding='utf-8'))
    callers = [r for r in functions if 'catalog.resolve_items_v6(' in r['definition']
               and (r['schema'], r['proname']) != ('catalog', 'resolve_items_v6')]
    if {(r['schema'], r['proname']) for r in callers} != {
        ('catalog', 'search_items'), ('public', 'api_resolve_package_links_legacy'),
        ('public', 'api_resolve_search_v4'), ('public', 'api_resolve_search_v4_links_legacy'),
    }:
        raise ValueError('The actual direct caller set changed; trace it before generating')
    definitions, pins = [], []
    for row in callers:
        if row['definition'].count('catalog.resolve_items_v6(') != 1:
            raise ValueError('Caller has an unexpected number of core invocations')
        definitions.append(row['definition'].replace('catalog.resolve_items_v6(', 'catalog.resolve_items_radiography_guarded(').rstrip().removesuffix(';') + ';\n')
        pins.append(row)
    # SQL callers that accept originals must recheck after OCR rewriting, too.
    for name in ('api_resolve_package', 'api_resolve_ocr_package'):
        row, = [r for r in functions if r['schema'] == 'public' and r['proname'] == name]
        pattern = r'(AS \$function\$\r?\n)(.*?)(\r?\n\$function\$;?)'
        matched = re.search(pattern, row['definition'], re.DOTALL)
        if not matched or not matched.group(2).strip().startswith('select '):
            raise ValueError('Package wrapper is not the reviewed single SQL expression')
        body = matched.group(2).strip()
        if not body.endswith(';'):
            raise ValueError('Package expression terminator changed')
        original_expression = '(\n' + body[:-1] + '\n)'
        replacement = ("select case when p_domain_code='health_diagnostics' then public.guard_radiography_package("
                       + original_expression + ',p_items) else ' + original_expression + ' end;')
        definition = row['definition'][:matched.start(2)] + replacement + row['definition'][matched.end(2):]
        definitions.append(definition.rstrip().removesuffix(';') + ';\n')
        pins.append(row)
    core, = [r for r in functions if r['schema'] == 'catalog' and r['proname'] == 'resolve_items_v6']
    # The delegated core is pinned even though its definition is not replaced.
    pins.append(core)
    prerequisites = ''.join(guard(row) for row in pins)
    prereq = [HERE / name for name in ('protocol-schema-PROPOSED.sql', 'radiography-gate-PROPOSED.sql', 'package-gate-PROPOSED.sql')]
    sql = ("-- ISOLATED CLINICAL CANDIDATE. NOT EXECUTED. NO IMPORTS OR COMMIT.\n"
           "begin;\nset local lock_timeout='250ms';\nset local statement_timeout='10s';\n"
           "set local idle_in_transaction_session_timeout='15s';\n" + prerequisites + '\n' +
           '\n'.join(p.read_text(encoding='utf-8') for p in prereq) + '\n' +
           '\n'.join(definitions) + '\nrollback;\n')
    with (output / 'integration-ROLLBACK-PROPOSED.sql').open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(sql)
    app_path, batch_path, types_path = [ROOT / 'apps/api/src' / name for name in ('app.ts', 'batch.ts', 'types.ts')]
    bases = {p.name: p.read_bytes() for p in (app_path, batch_path, types_path)}
    app, batch, types = [bases[name].decode('utf-8') for name in ('app.ts', 'batch.ts', 'types.ts')]
    app = replace_once(app, 'resolveBatchResponse(request, dependencies.rpc, origin);', 'resolveBatchResponse(request, dependencies.rpc, env, origin);')
    app = replace_once(app, 'async function resolveBatchResponse(request: Request, rpc: RpcClient, origin: string)', 'async function resolveBatchResponse(request: Request, rpc: RpcClient, env: Env, origin: string)')
    app = replace_once(app, "    const chosenRows = await rpc.call<SearchRow[]>('api_search', {", """    if (domain === 'health_diagnostics' && env.RADIOGRAPHY_PROTOCOL_GUARD_ENABLED === 'true') {
      const selection = await rpc.call<unknown>('api_validate_radiography_selection', {
        p_query: query,
        p_service_id: selectedId,
      });
      if (!isRecord(selection) || selection.selection_allowed !== true) {
        return json({ error: { code: 'selection_requires_clarification', message: 'Esta opción no confirma todos los detalles de tu búsqueda. Revisa la orden o precisa el estudio.' } }, 409, origin);
      }
    }
    const chosenRows = await rpc.call<SearchRow[]>('api_search', {""")
    app = replace_once(app, 'resolvePackagePayload(parsed.value, context, rpc),', "resolvePackagePayload(parsed.value, context, rpc, false, env.RADIOGRAPHY_PROTOCOL_GUARD_ENABLED === 'true'),")
    app = replace_once(app, 'resolvePackagePayload(parsed.value, context, rpc, true);', "resolvePackagePayload(parsed.value, context, rpc, true, env.RADIOGRAPHY_PROTOCOL_GUARD_ENABLED === 'true');")
    app = replace_once(app, '  fromOcr = false,\n): Promise<PackageResolutionResponse>', '  fromOcr = false,\n  guardRadiography = false,\n): Promise<PackageResolutionResponse>')
    app = replace_once(app, '  const effective = await segmentFreeFormPackageText(parsed, context.domain, rpc);', "  guardRadiography = guardRadiography && context.domain === 'health_diagnostics';\n  const effective = await segmentFreeFormPackageText(parsed, context.domain, rpc);")
    app = replace_once(app, "  const raw = await rpc.call<unknown>(fromOcr ? 'api_resolve_ocr_package' : 'api_resolve_package', {\n    p_items: effective.items,", """  const raw = await rpc.call<unknown>(guardRadiography ? 'api_resolve_radiography_package' : fromOcr ? 'api_resolve_ocr_package' : 'api_resolve_package', {
    p_items: effective.items,
    ...(guardRadiography ? { p_original_items: effective.original_items ?? [], p_from_ocr: fromOcr } : {}),""")
    app = replace_once(app, 'return segments === null ? parsed : { ...parsed, items: segments };', 'return segments === null ? parsed : { ...parsed, items: segments, original_items: [...segments] };')
    batch = replace_once(batch, 'export interface ParsedBatchRequest {\n  items: string[];', 'export interface ParsedBatchRequest {\n  items: string[];\n  /** Original lines retained before preparation and OCR correction. */\n  original_items?: string[];')
    batch = replace_once(batch, '  const prepared = extractPreparationQualifiers(items);', '  const originalItems = [...items];\n  const prepared = extractPreparationQualifiers(items);')
    batch = replace_once(batch, '      items: prepared.items,', '      items: prepared.items,\n      original_items: originalItems,')
    types = replace_once(types, 'export interface Env {', 'export interface Env {\n  /** Coordinated clinical release only; absent means disabled. */\n  RADIOGRAPHY_PROTOCOL_GUARD_ENABLED?: string;')
    candidates = {'app.ts': app.encode('utf-8'), 'batch.ts': batch.encode('utf-8'), 'types.ts': types.encode('utf-8')}
    candidate_dir = output / 'api/src'
    candidate_dir.mkdir(parents=True)
    for name, candidate in candidates.items():
        with (candidate_dir / name).open('xb') as handle:
            handle.write(candidate)
        patch = ''.join(difflib.unified_diff(bases[name].decode('utf-8').splitlines(keepends=True),
                                            candidate.decode('utf-8').splitlines(keepends=True),
                                            fromfile='a/apps/api/src/' + name, tofile='b/apps/api/src/' + name))
        with (output / (name + '.patch')).open('x', encoding='utf-8', newline='') as handle:
            handle.write(patch)
    if bases != {p.name: p.read_bytes() for p in (app_path, batch_path, types_path)}:
        raise ValueError('Root sources changed during preparation')
    result = {
        'proposal_only': True, 'sql_executed': False, 'formal_tests_executed': False,
        'snapshot_sha256': sha(snapshot.read_bytes()), 'sql_sha256': sha(sql.encode('utf-8')),
        'function_replacements': len(definitions), 'delegated_core_unchanged': True,
        'pinned_functions': [{k: r[k] for k in ('schema', 'proname', 'definition_md5', 'acl', 'owner')} for r in pins],
        'source_hashes': {name: sha(data) for name, data in bases.items()},
        'candidate_hashes': {name: sha(data) for name, data in candidates.items()},
        'root_sources_unchanged': True, 'data_imports_included': False,
        'template_hashes': {p.name: sha(p.read_bytes()) for p in prereq},
    }
    with (output / 'prepared.json').open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.snapshot), ensure_ascii=False))
