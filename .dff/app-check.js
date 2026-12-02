'use strict';
// Software-Check nach dem Playbook „Fixing AI Slop in normaler Software“ (reports/KI Slop in normaler Software.md).
// Prüft ein Software-Repo (JS/Electron/Capacitor, Python, C#/.NET) automatisch und ohne Netz.
// Aufruf: node .dff/app-check.js <repo-ordner> [--write]  (im Software-Repo) bzw. node server/app-check.js … (in DFF Studios)
// --write legt .dff/app-check.json an; DFF Studios zeigt das Ergebnis im Projekt unter „Software-Check“.
const fs = require('fs');
const path = require('path');

const VERSION = 1;
const SKIP = new Set(['.git', '.dff', '.claude', 'node_modules', 'dist', 'build', 'out', 'bin', 'obj', '.venv', 'venv', 'env', '__pycache__', '.pytest_cache', '.mypy_cache',
  '.gradle', 'artifacts', 'vendor', 'www', 'release', '.next', 'coverage', 'packages', '.vs', '.idea', 'site-packages', 'Pods', 'DerivedData']);
const CODE = /\.(js|mjs|cjs|ts|tsx|jsx|py|cs|xaml|axaml|html|kt|java|vue|svelte)$/i;
const TEXT = /\.(js|mjs|cjs|ts|tsx|jsx|py|cs|xaml|axaml|html|css|scss|json|ya?ml|toml|ini|cfg|md|txt|xml|gradle|properties|props|targets|csproj|env)$/i;

function walk(dir, base = dir, out = []) {
  let list;
  try { list = fs.readdirSync(dir, { withFileTypes: true }); } catch { return out; }
  for (const e of list) {
    if (SKIP.has(e.name)) continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, base, out);
    else if (e.isFile()) { let size = 0; try { size = fs.statSync(p).size; } catch { /* weg */ } out.push({ rel: path.relative(base, p).replace(/\\/g, '/'), abs: p, size }); }
  }
  return out;
}
const read = f => { try { return fs.readFileSync(f, 'utf8'); } catch { return ''; } };
// Kommentare und Docstrings entfernen, damit nur echter Code und echte Oberflächentexte zählen (grob, reicht für Muster)
function stripComments(t, rel) {
  if (/\.py$/.test(rel)) return t.replace(/("""|''')[\s\S]*?\1/g, '""').replace(/(^|\s)#.*$/gm, '$1');
  if (/\.(js|mjs|cjs|ts|tsx|jsx|cs|kt|java|vue|svelte)$/.test(rel)) return t.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[\s;{}])\/\/.*$/gm, '$1');
  return t;
}
const item = (id, label, state, detail) => ({ id, label, state, detail: detail || '' });
const list = (arr, n = 5) => arr.slice(0, n).join(', ') + (arr.length > n ? ' … (' + arr.length + ')' : '');
const isTest = rel => /(^|\/)(tests?|spec|__tests__|e2e)\/|\.(test|spec)\.[jt]sx?$|(^|\/)test_[^/]+\.py$|_test\.py$|\.Tests?\//i.test(rel);

// Floskeln (Leitplanke 10) – deutsch und englisch
const SLOP = [/\bnahtlos\w*/i, /\bmühelos\w*/i, /\bganz einfach\b/i, /\bEntdecke\b/, /\bMehr als nur\b/i, /\bEgal ob\b[^.]{1,60}\boder\b/i, /\bnicht nur\b[^.]{1,50}\bsondern\b/i,
  /\btauche ein\b/i, /\bRevolutionier\w*/i, /\bseamless(ly)?\b/i, /\beffortless(ly)?\b/i, /\bunlock\b/i, /\belevate\b/i, /\bsupercharge\b/i, /\bnot just\b[^.]{1,50}\bbut\b/i,
  /\bdelve\b/i, /\bgame[- ]chang\w*/i, /\bwhether you'?re\b/i, /\bin today'?s fast-paced\b/i, /\bLorem ipsum\b/i];
// Schlüsselmuster (Leitplanke 2)
const KEYS = [[/AIza[0-9A-Za-z_-]{35}/, 'Google-API-Schlüssel'], [/\bghp_[0-9A-Za-z]{36}\b|\bgithub_pat_[0-9A-Za-z_]{40,}/, 'GitHub-Token'], [/\bsk-(proj-|ant-)?[0-9A-Za-z_-]{32,}/, 'OpenAI/Anthropic-Schlüssel'],
  [/\bAKIA[0-9A-Z]{16}\b/, 'AWS-Schlüssel'], [/-----BEGIN (RSA |EC |OPENSSH |)PRIVATE KEY-----\s*\r?\n[A-Za-z0-9+/=]{40,}/, 'privater Schlüssel'], [/\bxox[baprs]-[0-9A-Za-z-]{10,}/, 'Slack-Token'], [/\bsk_live_[0-9A-Za-z]{20,}/, 'Stripe-Live-Schlüssel']];

// Nur Dateien, die Git kennt (eingecheckt oder neu, nicht ignoriert); ohne Git: alles außer SKIP
function repoFiles(dir) {
  try {
    const out = require('child_process').execFileSync('git', ['ls-files', '-co', '--exclude-standard', '-z'], { cwd: dir, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, stdio: ['ignore', 'pipe', 'ignore'] });
    const rels = out.split('\0').filter(Boolean).filter(rel => !rel.split('/').some(p => SKIP.has(p)));
    if (rels.length) return rels.map(rel => { const abs = path.join(dir, rel); try { return { rel, abs, size: fs.statSync(abs).size }; } catch { return null; } }).filter(Boolean);
  } catch { /* kein Git */ }
  return walk(dir);
}
// Fremdcode, Werkzeuge, Doku und die Prüfskripte selbst zählen nicht als Produktcode
const VENDOR = /(^|\/)(third_party|thirdparty|external|extern|vendored|scripts|tools|docs?|devops|benchmark|mockups?)\//i;
const SELF = /(^|\/)(app-check|game-check)\.js$/;

function check(dir) {
  const files = repoFiles(dir);
  const has = re => files.some(f => re.test(f.rel));
  const src = files.filter(f => CODE.test(f.rel) && f.size < 800000 && !/\.min\.js$/.test(f.rel)).map(f => ({ f, t: stripComments(read(f.abs), f.rel) }));
  const prod = src.filter(x => !isTest(x.f.rel) && !VENDOR.test(x.f.rel) && !SELF.test(x.f.rel));
  const all = prod.map(x => x.t).join('\n');
  const pkg = (() => { try { return JSON.parse(read(path.join(dir, 'package.json'))); } catch { return null; } })();
  const deps = pkg ? Object.assign({}, pkg.dependencies, pkg.devDependencies) : {};
  const langs = [pkg && 'JS', has(/\.py$/) && 'Python', has(/\.(cs|csproj)$/) && 'C#', has(/\.(kt|java)$/) && 'Android'].filter(Boolean);
  const electron = !!deps.electron || /require\(['"]electron['"]\)/.test(all);
  const capacitor = !!deps['@capacitor/core'] || has(/capacitor\.config\.(json|ts|js)$/);
  const ci = files.filter(f => /^\.github\/workflows\//.test(f.rel)).map(f => read(f.abs)).join('\n');
  const A = [];

  // 1. Tests (Testanzahl > 0, in CI)
  {
    const tests = files.filter(f => isTest(f.rel) && CODE.test(f.rel));
    const runs = /(npm (run )?test|node --test|scripts\/gate\.js|pytest|python -m (pytest|unittest)|dotnet test|vitest|jest|gradlew test)/i.test(ci);
    const script = pkg && pkg.scripts && pkg.scripts.test && !/no test specified/.test(pkg.scripts.test);
    A.push(item('tests', 'Automatische Tests, die in CI laufen (Testanzahl > 0)', tests.length && runs ? 'ok' : tests.length ? 'warn' : 'bad',
      tests.length ? tests.length + ' Testdateien' + (runs ? ', laufen in CI – Anzahl im Log prüfen' : script ? ', nur lokal (npm test), nicht in CI' : ', nicht in CI') : 'keine Tests gefunden'));
  }
  // 2. Schlüssel und Geheimnisse im Repo
  {
    const fileHits = files.filter(f => /(^|\/)(\.env(\.[\w-]+)?|[^/]*\.(jks|keystore|p12|pfx|pem|key)|keystore\.b64|[^/]*credentials[^/]*\.json|google-services\.json|client_secret[^/]*\.json|stammdaten\.json)$/i.test(f.rel) && !/\.(example|sample|template)$/i.test(f.rel));
    const textHits = [];
    for (const f of files) {
      if (!TEXT.test(f.rel) || f.size > 500000 || /package-lock\.json$|\.lock$/.test(f.rel) || isTest(f.rel) || SELF.test(f.rel)) continue;
      const t = read(f.abs).replace(/AKIA[0-9A-Z]*EXAMPLE/g, '');
      for (const [re, name] of KEYS) if (re.test(t)) { textHits.push(f.rel + ' (' + name + ')'); break; }
    }
    const hits = fileHits.map(f => f.rel).concat(textHits);
    A.push(item('secrets', 'Keine Schlüssel, Keystores oder Zugangsdaten im Repo', hits.length ? 'bad' : 'ok', hits.length ? list(hits) + ' – entfernen, als Secret ablegen, Schlüssel tauschen' : 'nichts gefunden'));
  }
  // 3. Abhängigkeiten fest gepinnt (Leitplanke 6)
  {
    const loose = [];
    if (pkg) for (const [n, v] of Object.entries(deps)) if (/^[\^~><*]|^latest$|\|\||\sx\b/.test(String(v))) loose.push(n + '@' + v);
    const lock = !pkg || has(/^(package-lock\.json|npm-shrinkwrap\.json|pnpm-lock\.yaml|yarn\.lock)$/);
    const req = files.filter(f => /(^|\/)(requirements[^/]*|constraints[^/]*)\.txt$/i.test(f.rel));
    let pyLoose = 0, pyAll = 0;
    for (const f of req) for (const l of read(f.abs).split('\n')) { const s = l.replace(/#.*/, '').trim(); if (!s || s.startsWith('-')) continue; pyAll++; if (!/==/.test(s)) pyLoose++; }
    const pyproj = read(path.join(dir, 'pyproject.toml'));
    const csFloat = files.filter(f => /\.(csproj|props)$/.test(f.rel)).filter(f => /Version="[^"]*\*[^"]*"/.test(read(f.abs))).map(f => f.rel);
    const notes = [];
    if (loose.length) notes.push(loose.length + ' npm-Pakete mit ^/~ (' + list(loose, 3) + ')');
    if (!lock) notes.push('keine Lock-Datei');
    if (pyLoose) notes.push(pyLoose + ' von ' + pyAll + ' Python-Paketen ohne ==');
    if (!req.length && /dependencies\s*=/.test(pyproj) && !has(/(poetry|uv|pdm)\.lock$/)) notes.push('pyproject ohne Lock-Datei');
    if (csFloat.length) notes.push('NuGet mit * in ' + list(csFloat, 2));
    const audit = /(npm audit|osv-scanner|pip-audit|safety check|dotnet list package --vulnerable|dependabot|renovate)/i.test(ci) || has(/^\.github\/dependabot\.ya?ml$/);
    if (!audit) notes.push('keine Prüfung auf bekannte Lücken in CI (npm audit / pip-audit / OSV-Scanner)');
    A.push(item('deps', 'Abhängigkeiten fest gepinnt und auf Lücken geprüft', loose.length > 5 || pyLoose > 5 ? 'bad' : notes.length ? 'warn' : 'ok', notes.join('; ') || 'gepinnt, Lock-Datei da, Prüfung in CI'));
  }
  // 4. Electron-Grundschutz (Leitplanke 3)
  if (electron) {
    const wins = prod.filter(x => /new BrowserWindow\s*\(/.test(x.t));
    const bad = [];
    for (const { f, t } of wins) {
      if (/nodeIntegration\s*:\s*true/.test(t)) bad.push(f.rel + ': nodeIntegration an');
      if (/contextIsolation\s*:\s*false/.test(t)) bad.push(f.rel + ': contextIsolation aus');
      if (/sandbox\s*:\s*false/.test(t) || !/sandbox\s*:\s*true/.test(t)) bad.push(f.rel + ': sandbox nicht ausdrücklich an');
      if (/webSecurity\s*:\s*false/.test(t)) bad.push(f.rel + ': webSecurity aus');
    }
    const nav = /setWindowOpenHandler/.test(all) && /will-navigate/.test(all);
    const csp = /Content-Security-Policy/i.test(all);
    const ext = /shell\.openExternal\(/.test(all);
    const extGuard = /openExternal[\s\S]{0,300}(https?:|startsWith|URL\(|allow)|(https?:|startsWith|URL\(|allow)[\s\S]{0,300}openExternal/i.test(all);
    const notes = bad.slice();
    if (!nav) notes.push('Navigation/neue Fenster nicht abgefangen (will-navigate, setWindowOpenHandler)');
    if (!csp) notes.push('keine Content-Security-Policy');
    if (ext && !extGuard) notes.push('shell.openExternal ohne erkennbare Prüfung');
    A.push(item('electron', 'Electron: contextIsolation, sandbox, kein nodeIntegration, CSP, Navigation gesperrt', bad.some(b => /nodeIntegration|contextIsolation|webSecurity/.test(b)) ? 'bad' : notes.length ? 'warn' : 'ok',
      notes.length ? list(notes, 4) : wins.length + ' Fenster geprüft'));
  }
  // 5. Android/Capacitor
  {
    const man = files.filter(f => /AndroidManifest\.xml$/.test(f.rel) && !/build\//.test(f.rel));
    if (man.length || capacitor) {
      const notes = [];
      for (const f of man) {
        const t = read(f.abs);
        if (/<application/.test(t) && !/android:allowBackup="false"/.test(t)) notes.push(f.rel + ': allowBackup nicht aus');
        if (/<(activity|service|receiver|provider)\b(?![^>]*android:exported)[^>]*>/.test(t)) notes.push(f.rel + ': exported nicht überall gesetzt');
        if (/usesCleartextTraffic="true"/.test(t)) notes.push(f.rel + ': Klartext-HTTP erlaubt');
      }
      const cap = read(path.join(dir, 'capacitor.config.json')) + read(path.join(dir, 'capacitor.config.ts'));
      if (/cleartext"?\s*:\s*true/.test(cap)) notes.push('Capacitor: server.cleartext an');
      if (/"?url"?\s*:\s*["']http/.test(cap)) notes.push('Capacitor: server.url gesetzt (lädt fremde Seite)');
      A.push(item('android', 'Android: kein Backup sensibler Daten, exported gesetzt, kein Klartext', notes.some(n => /Klartext|cleartext|server\.url/.test(n)) ? 'bad' : notes.length ? 'warn' : 'ok', notes.join('; ') || man.length + ' Manifest(e) geprüft'));
    }
  }
  // 6. KI-Modelle: kein Pickle, Download mit Prüfsumme
  {
    const modelRef = /\.(gguf|safetensors|onnx|ckpt|pth)\b|hf_hub_download|snapshot_download|from_pretrained|huggingface\.co\//i;
    const users = prod.filter(x => modelRef.test(x.t));
    if (users.length) {
      const own = src.filter(x => !isTest(x.f.rel) && !SELF.test(x.f.rel) && !VENDOR.test(x.f.rel));
      const pickle = own.filter(x => /\b(torch\.load|joblib\.load)\s*\(/.test(x.t) && !/weights_only\s*=\s*True/.test(x.t) || /\bpickle\.load\s*\(/.test(x.t) && /\.(pkl|pickle)\b/.test(x.t)).map(x => x.f.rel);
      const pt = own.filter(x => /\.(pt|pth|ckpt)['"]/.test(x.t)).map(x => x.f.rel);
      const dl = users.filter(x => /(https?:\/\/|hf_hub_download|urlretrieve|requests\.get|fetch\(|DownloadFile|HttpClient)/.test(x.t));
      const hash = /sha256|SHA256|createHash\(['"]sha256|hashlib\.sha256|expected_hash|checksum/i.test(all);
      const notes = [];
      if (pickle.length) notes.push('Pickle-Laden ohne weights_only: ' + list(pickle, 3));
      if (pt.length) notes.push('Pickle-Formate (.pt/.pth/.ckpt) referenziert: ' + list(pt, 3));
      if (dl.length && !hash) notes.push('Modell-Download ohne erkennbare SHA-256-Prüfung');
      if (dl.length && /\b(main|latest)\b['"]?\s*[,)]/.test(dl.map(x => x.t).join('\n')) && /revision/.test(all) === false) notes.push('Revision nicht fest gepinnt');
      A.push(item('models', 'KI-Modelle: GGUF/safetensors, fester Stand, SHA-256 nach Download', pickle.length ? 'bad' : notes.length ? 'warn' : 'ok', notes.join('; ') || users.length + ' Dateien mit Modellbezug, Prüfsumme vorhanden'));
    }
  }
  // 7. Cloud-KI und personenbezogene Daten (Leitplanke 11)
  {
    const cloud = prod.filter(x => /(api\.openai\.com|generativelanguage\.googleapis|api\.anthropic\.com|openai\.OpenAI\(|from openai import|@google\/generative-ai|google\.generativeai|anthropic\.Anthropic\(|api\.mistral\.ai|api\.groq\.com)/.test(x.t)).map(x => x.f.rel);
    const personal = /(lebenslauf|resume|\bcv\b|bewerb|anschreiben|rechnung|invoice|iban|steuer)/i.test(all);
    A.push(item('cloudai', 'Personenbezogene Inhalte gehen nicht an Cloud-KI', cloud.length && personal ? 'warn' : 'ok',
      cloud.length ? 'Cloud-KI in ' + list(cloud, 3) + (personal ? ' – prüfen, dass keine Lebensläufe/Rechnungsdaten rausgehen; sonst DSGVO-Pflichten und Hinweis in der App' : '') : 'keine Cloud-KI-Aufrufe gefunden'));
  }
  // 8. Gefährliche Muster im Code
  {
    const H = [];
    for (const { f, t } of prod) {
      if (/\.(js|mjs|cjs|ts|tsx|jsx|html|vue|svelte)$/.test(f.rel)) {
        // Zeilen mit dem Kommentar „html-geprüft“ wurden von Hand geprüft (nur feste Vorlagen oder maskierte Daten) – Rohtext, da t ohne Kommentare ist
        const raw = read(f.abs).split('\n').filter(l => !/html-geprüft/.test(l)).join('\n');
        const n = (raw.match(/\.(innerHTML|outerHTML)\s*\+?=\s*(?!['"`]\s*['"`]?\s*;)(?![`'"][^`'"$]*[`'"]\s*;)/g) || []).length + (raw.match(/insertAdjacentHTML\(/g) || []).length;
        if (n) H.push(f.rel + ' (' + n + '× innerHTML)');
        if (/\beval\s*\(|new Function\s*\(/.test(t)) H.push(f.rel + ' (eval)');
      }
      if (/\.py$/.test(f.rel)) {
        if (/shell\s*=\s*True/.test(t)) H.push(f.rel + ' (shell=True)');
        if (/(?<![.\w]|def\s)(eval|exec)\s*\(/.test(t)) H.push(f.rel + ' (eval/exec)');
        if (/yaml\.load\s*\((?![^)]*SafeLoader)/.test(t)) H.push(f.rel + ' (yaml.load)');
        if (/verify\s*=\s*False/.test(t)) H.push(f.rel + ' (TLS-Prüfung aus)');
      }
      if (/\.cs$/.test(f.rel)) {
        if (/BinaryFormatter/.test(t)) H.push(f.rel + ' (BinaryFormatter)');
        if (/ServerCertificateCustomValidationCallback\s*=\s*[^;]*=>\s*true/.test(t)) H.push(f.rel + ' (TLS-Prüfung aus)');
        if (/UseShellExecute\s*=\s*true/.test(t) && /Arguments\s*=\s*\$?"/.test(t)) H.push(f.rel + ' (Prozessstart mit Shell)');
      }
    }
    const hard = H.filter(x => /eval|shell=True|BinaryFormatter|TLS/.test(x));
    A.push(item('patterns', 'Keine riskanten Muster (innerHTML mit Daten, eval, shell=True, TLS aus)', hard.length > 2 ? 'bad' : H.length ? 'warn' : 'ok', H.length ? list(H, 5) + ' – innerHTML nur mit escapten Daten' : 'nichts gefunden'));
  }
  // 9. Eigener Look statt Vibe-Code-Standard (Leitplanke 9). „Kein Blau“ gilt nur für die DFF-Studios-App selbst –
  //    alle anderen Projekte behalten ihre eigenen Farben (Entscheidung des Nutzers, 02.12.2026).
  {
    const ownApp = (() => { try { return JSON.parse(read(path.join(dir, 'package.json'))).name === 'dff-studios'; } catch { return false; } })();
    const css = files.filter(f => /\.(css|scss|xaml|axaml|html|tsx|jsx|vue|svelte)$/.test(f.rel) && f.size < 600000 && !VENDOR.test(f.rel) && !isTest(f.rel)).map(f => ({ f, t: read(f.abs) }));
    const notes = [];
    const inter = css.filter(x => /font-family\s*:\s*['"]?Inter\b|FontFamily="Inter|fonts\.googleapis\.com\/css2?\?family=Inter\b/.test(x.t)).map(x => x.f.rel);
    const grad = css.filter(x => /#667eea|#764ba2|from-(indigo|purple|violet)-\d00|bg-indigo-500/i.test(x.t)).map(x => x.f.rel);
    const blue = !ownApp ? [] : css.filter(x => /#(1e90ff|0000ff|007bff|0d6efd|2563eb|3b82f6|1d4ed8|60a5fa|0078d4|4169e1)\b|\b(blue|royalblue|dodgerblue)\s*[;"']/i.test(x.t)).map(x => x.f.rel);
    const emojiHead = css.filter(x => /<h[1-3][^>]*>\s*[\u{1F300}-\u{1FAFF}☀-➿]/u.test(x.t)).map(x => x.f.rel);
    const tokens = css.some(x => /:root\s*\{[^}]*--[\w-]+\s*:/.test(x.t)) || has(/(tokens|theme|colors)\.(css|json|ts|js|xaml)$/i) || css.some(x => /<ResourceDictionary/.test(x.t));
    if (inter.length) notes.push('Inter als Schrift (' + list(inter, 2) + ')');
    if (grad.length) notes.push('Standard-Lila/Indigo-Verlauf (' + list(grad, 2) + ')');
    if (blue.length) notes.push('Blau in ' + list(blue, 3) + ' (Regel der DFF-Studios-App: kein Blau)');
    if (emojiHead.length) notes.push('Emoji in Überschriften (' + list(emojiHead, 2) + ')');
    if (!tokens && css.length) notes.push('keine zentralen Farb-/Design-Tokens');
    A.push(item('look', ownApp ? 'Eigenes Design-System, kein Vibe-Code-Standardlook, kein Blau' : 'Eigenes Design-System, kein Vibe-Code-Standardlook', grad.length || blue.length > 2 ? 'bad' : notes.length ? 'warn' : css.length ? 'ok' : 'na', notes.join('; ') || (css.length ? 'Tokens vorhanden, keine Standardmuster' : 'keine Oberfläche gefunden')));
  }
  // 10. Floskeln in Oberfläche und Store-Texten (Leitplanke 10)
  {
    const hits = [];
    for (const f of files) {
      if (f.size > 400000 || /(^|\/)(CLAUDE|AGENTS|ARCHITECTURE|SECURITY|CHANGELOG|LICENSE|NOTICE)[^/]*$/i.test(f.rel) || isTest(f.rel) || /(^|\/)(docs?|\.github|scripts|devops|benchmark)\//i.test(f.rel)) continue;
      const store = /(^|\/)(store|listing|press|marketing|landing)[^/]*\//i.test(f.rel) || /(^|\/)README\.md$/i.test(f.rel);
      if (!store && !/\.(js|ts|tsx|jsx|py|cs|xaml|axaml|html|json|po|resx|strings)$/.test(f.rel)) continue;
      const t = store ? read(f.abs) : stripComments(read(f.abs), f.rel);
      const parts = store ? [t] : (t.match(/"(?:[^"\\\n]|\\.){14,}"|'(?:[^'\\\n]|\\.){14,}'|>[^<>{}\n]{14,}</g) || []).filter(s => /[a-zäöü]{3,}\s+[a-zäöü]{3,}/i.test(s));
      // Verbotslisten (z. B. in Prompts: „VERBOTEN: nahtlos …“) sind keine Floskeln im Text
      for (const s of parts.filter(x => !/verboten|forbidden|do not use|nicht verwenden/i.test(x))) for (const re of SLOP) { const m = re.exec(s); if (m) { hits.push(f.rel + ': „' + m[0].trim() + '“'); break; } }
    }
    const u = [...new Set(hits)];
    A.push(item('prose', 'Keine Floskeln in Oberfläche, Fehlermeldungen und Store-Text', u.length > 4 ? 'bad' : u.length ? 'warn' : 'ok', u.length ? list(u, 5) : 'keine Floskeln aus der Lint-Liste gefunden'));
  }
  // 11. Sicherheitsprüfungen in CI (gitleaks, Semgrep …)
  {
    const g = [['Geheimnisse', /gitleaks|trufflehog|detect-secrets/i], ['Code-Muster', /semgrep|codeql|bandit|eslint-plugin-security|security-code-scan/i], ['SBOM', /cyclonedx|syft|sbom/i]];
    const found = g.filter(([, re]) => re.test(ci)).map(([n]) => n), miss = g.filter(([n]) => !found.includes(n)).map(([n]) => n);
    A.push(item('ci', 'Kostenlose Sicherheits-Gates in CI (gitleaks, Semgrep, SBOM)', !ci ? 'bad' : found.length >= 2 ? 'ok' : 'warn', !ci ? 'kein CI-Workflow' : (found.length ? 'da: ' + found.join(', ') : 'keine') + (miss.length ? ' · fehlt: ' + miss.join(', ') : '')));
  }
  // 12. Pflicht-Dokumente: SECURITY.md (CRA), Datenschutz, Changelog
  {
    const sec = has(/(^|\/)SECURITY\.md$/i), priv = has(/(datenschutz|privacy)[^/]*\.(md|html|txt)$/i), log = has(/(^|\/)(CHANGELOG|CHANGES|HISTORY)(\.md)?$/i) || has(/(^|\/)(changelog|release[-_]?notes)[^/]*\.(md|json)$/i);
    const miss = [!sec && 'SECURITY.md mit Meldeadresse (CRA)', !priv && 'Datenschutzerklärung', !log && 'Changelog'].filter(Boolean);
    A.push(item('docs', 'SECURITY.md, Datenschutzerklärung und Changelog vorhanden', !sec ? 'bad' : miss.length ? 'warn' : 'ok', miss.length ? 'fehlt: ' + miss.join(', ') : 'alles da'));
  }
  // 13. Claude-Leitplanken: Deny-Regeln, kurze CLAUDE.md mit Software-Check, ARCHITECTURE.md
  {
    const st = read(path.join(dir, '.claude', 'settings.json'));
    const deny = /"deny"\s*:\s*\[[^\]]*\S/.test(st);
    const cm = read(path.join(dir, 'CLAUDE.md'));
    const rails = /Software-Check|app-check/.test(cm);
    const arch = has(/(^|\/)ARCHITECTURE\.md$/i);
    const lines = cm ? cm.split('\n').length : 0;
    const miss = [!deny && 'Deny-Regeln in .claude/settings.json', !rails && 'Software-Check-Baustein in CLAUDE.md', !arch && 'ARCHITECTURE.md'].filter(Boolean);
    A.push(item('rails', 'Claude-Leitplanken: Deny-Regeln, CLAUDE.md mit Software-Check, ARCHITECTURE.md', miss.length >= 2 ? 'bad' : miss.length ? 'warn' : 'ok',
      (miss.length ? 'fehlt: ' + miss.join(', ') : 'alles da') + (lines > 250 ? ' · CLAUDE.md hat ' + lines + ' Zeilen (Ziel: kurz)' : '')));
  }
  // 14. Wartbarkeit: keine Riesendateien
  {
    const big = prod.map(x => x.f).filter(f => f.size > 60000 && !/\.(html|json|xaml)$/.test(f.rel)).sort((a, b) => b.size - a.size);
    A.push(item('size', 'Keine Riesendateien (wartbar für eigene Bugfixes)', big.length > 3 ? 'bad' : big.length ? 'warn' : 'ok', big.length ? list(big.map(f => f.rel + ' (' + Math.round(f.size / 1024) + ' KB)'), 4) : 'alle Code-Dateien unter 60 KB'));
  }
  // 15. Fachpflicht E-Rechnung (nur Rechnungs-Software)
  {
    const readme = read(path.join(dir, 'README.md'));
    const invoicing = /\b(rechnung|invoice|faktur)/i.test(path.basename(dir) + ' ' + readme.slice(0, 2000) + ' ' + (pkg && (pkg.name + ' ' + (pkg.description || '')) || ''));
    if (invoicing) {
      const fmt = /xrechnung|zugferd|factur-?x|EN\s?16931|urn:cen\.eu:en16931/i.test(all);
      const kosit = /kosit|validator-configuration-xrechnung|validationtool/i.test(all + ci + files.filter(f => isTest(f.rel)).map(f => read(f.abs)).join('\n'));
      const golden = files.some(f => isTest(f.rel) && /\.(xml)$/i.test(f.rel)) || files.some(f => /(golden|fixtures?)\/.*\.xml$/i.test(f.rel));
      const gobd = /festgeschrieben|unveränderbar|storno|gobd|locked|finalized/i.test(all);
      const miss = [!fmt && 'XRechnung/ZUGFeRD (EN 16931)', !kosit && 'KoSIT-Validator in Tests/CI', !golden && 'Golden-File-Tests (XML)', !gobd && 'Festschreibung/Storno (GoBD)'].filter(Boolean);
      A.push(item('einvoice', 'E-Rechnung und GoBD: EN 16931, KoSIT-Validator, Golden Files, Festschreibung', !fmt ? 'bad' : miss.length ? 'warn' : 'ok', miss.length ? 'fehlt: ' + miss.join(', ') + ' (Ausstellungspflicht ab 2027/2028)' : 'alles erkennbar vorhanden'));
    }
  }

  const pts = { ok: 2, warn: 1, bad: 0 }, rated = A.filter(x => x.state !== 'na');
  const score = rated.length ? Math.round(rated.reduce((s, x) => s + pts[x.state], 0) / (rated.length * 2) * 100) : 0;
  return { version: VERSION, kind: 'software', at: new Date().toISOString(), stack: langs.join(' + ') + (electron ? ' · Electron' : '') + (capacitor ? ' · Capacitor' : ''), score, auto: A };
}

module.exports = { check, VERSION };

if (require.main === module) {
  const dir = process.argv[2];
  if (!dir) { console.error('Aufruf: node .dff/app-check.js <repo-ordner> [--write]'); process.exit(1); }
  const r = check(path.resolve(dir));
  const mark = { ok: '✔', warn: '!', bad: '✖', na: '–' };
  console.log((r.stack || 'Software') + ' · automatisch ' + r.score + ' %');
  for (const x of r.auto) console.log(' ' + mark[x.state] + ' ' + x.label + (x.detail ? '\n     ' + x.detail : ''));
  if (process.argv.includes('--write')) {
    fs.mkdirSync(path.join(dir, '.dff'), { recursive: true });
    fs.writeFileSync(path.join(dir, '.dff', 'app-check.json'), JSON.stringify(r, null, 2) + '\n');
    console.log('geschrieben: .dff/app-check.json');
  }
}
