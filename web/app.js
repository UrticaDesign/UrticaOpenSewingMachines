(function () {
  "use strict";
  var D = JSON.parse(document.getElementById("data").textContent);
  var REDAKTOR = D.utgave === "redaktor";
  var UTKAST = D.utgave === "utkast"; // åpen for alle, med kilder som ikke er sjekket, men uten strømrådene. Tekstene ligger i web/utkast.json.
  // I en innebygd visning er nedlasting og utskrift stengt. Da vises bare kopiering.
  var INNEBYGD = (function () { try { return window.self !== window.top; } catch (e) { return true; } })();
  var NOKKEL = "urtica-opensewingmachines";
  var KRYSS = ["fakta", "sikkerhet", "kobling", "rettigheter", "presisjon"];
  var ENKLE = ["aar", "sted", "sting", "drivverk", "naal", "naalretning", "spole", "spenning"];
  var SPRAAK = ["no", "da", "sv", "en"], SPRAAKNAVN = { no: "Norsk", da: "Dansk", sv: "Svenska", en: "English", de: "Deutsch" };
  var UIPLASS = { no: 0, en: 1, da: 2, sv: 3 }; // rekkefølgen i ui.json
  // Hundretallet i kildenummeret viser typen: 100 bruksanvisning, 200 service og så videre.
  var GRUPPER = [1, 2, 3, 4, 5, 6, 7];
  var kilde = {}, kildeNr = {}, maskin = {};
  D.kilder.sort(function (a, b) { return gruppe(a) - gruppe(b) || a.nr - b.nr; });
  D.kilder.forEach(function (k) { kilde[k.id] = k; kildeNr[k.nr] = k; });
  function nrSerie(g) { return t("nr_serie", { fra: g + "01", til: g + "99" }); }
  function gruppe(k) { return Math.floor(k.nr / 100) % 10; }
  D.maskiner.forEach(function (m) { maskin[m.id] = m; });

  var S = { spraak: "no", teknisk: false, slash: true, husk: false, avgj: {}, navn: "" };
  // lager: "venter" mens databasen kobles til, "paa" når den svarer, "av" når den ikke finnes. ko: avgjørelser som ikke er sendt.
  var lager = REDAKTOR && window.claude && typeof window.claude.use === "function" ? "venter" : "av", samling = null, ko = {}, sender = false, feilet = false;
  var utkast = {}, aapne = {}, sist = "";
  if (lager === "venter") S.teknisk = true; // redaktøren trenger kildesidene med en gang
  var sok = tomtSok(), finnSvar = {}, trygg = { motor: "", svar: {}, grad: -1 }, koFilter = { type: "" };
  function tomtSok() { return { q: "", vis: false, merke: "", drivverk: "", spolesystem: "", stingtype: "", fra: "", til: "" }; }

  // ---------- lagring, bare når brukeren har valgt det ----------
  try {
    var l = JSON.parse(localStorage.getItem(NOKKEL) || "null");
    if (l && l.husk) {
      S.husk = true; S.spraak = SPRAAK.indexOf(l.spraak) >= 0 ? l.spraak : "no"; S.teknisk = S.teknisk || !!l.teknisk; S.slash = l.slash !== false;
      S.navn = String(l.navn || "").slice(0, 120);
    }
    if (l) S.avgj = godeAvgj(l.avgjorelser);
  } catch (e) { /* uten lagring virker alt likevel */ }
  function avgjListe() { return Object.keys(S.avgj).map(function (i) { return S.avgj[i]; }); }
  function lagre() {
    try {
      // Med felles lagring ligger bare det som ikke er sendt ennå, i nettleseren.
      var usendt = Object.keys(ko).map(function (i) { return ko[i]; }), avgj = lager === "av" ? avgjListe() : usendt;
      if (S.husk) localStorage.setItem(NOKKEL, JSON.stringify({ husk: true, spraak: S.spraak, teknisk: S.teknisk, slash: S.slash, navn: S.navn, avgjorelser: avgj }));
      else if (lager !== "av" && usendt.length) localStorage.setItem(NOKKEL, JSON.stringify({ husk: false, avgjorelser: usendt }));
      else localStorage.removeItem(NOKKEL);
      return true;
    } catch (e) { return false; }
  }

  // ---------- felles lagring ----------
  // Når siden åpnes på claude.ai, lagres hver avgjørelse i sidens egen database med en gang.
  // Som frittstående fil finnes ikke databasen, og da brukes nettleseren og nedlasting.
  function startLager() {
    if (lager === "av") return;
    Object.keys(S.avgj).forEach(function (i) { ko[i] = S.avgj[i]; });
    window.claude.use("db").then(function (db) {
      if (!db) return lagerAv();
      samling = db.collection("avgjorelser");
      samling.onSnapshot(function (snap) {
        if (snap.metadata.fromCache) return;
        var ny = {}, foer = JSON.stringify(S.avgj);
        snap.docs.forEach(function (d) { Object.assign(ny, godeAvgj([d.data()])); });
        if (lager === "venter") {
          // Første svar: det som ble sjekket før felles lagring fantes, sendes inn hvis databasen ikke har en like ny avgjørelse.
          Object.keys(ko).forEach(function (i) { if (ny[i] && ny[i].dato >= ko[i].dato) delete ko[i]; });
          lager = "paa";
        }
        Object.keys(ko).forEach(function (i) { ny[i] = ko[i]; });
        S.avgj = sortert(ny);
        if (!S.navn) avgjListe().forEach(function (a) { S.navn = S.navn || a.navn; });
        if (JSON.stringify(S.avgj) !== foer) tegn(document.activeElement && document.activeElement.id);
        sendKo(); visLager();
      }, lagerAv);
    }, lagerAv);
  }
  function sortert(x) { var r = {}; Object.keys(x).sort().forEach(function (i) { r[i] = x[i]; }); return r; }
  function lagerAv() { if (lager === "av") return; lager = "av"; lagre(); tegn(document.activeElement && document.activeElement.id); }
  function sendKo() {
    var i = Object.keys(ko)[0];
    if (sender || lager !== "paa" || !i) return;
    var a = ko[i]; sender = true;
    samling.doc(i).set(a).then(function () {
      sender = false; feilet = false; if (ko[i] === a) delete ko[i];
      lagre(); visLager(); sendKo();
    }, function () {
      sender = false; feilet = true; lagre(); visLager(); setTimeout(sendKo, 10000);
    });
  }
  function avgjoer(a) {
    S.avgj[a.id] = a; S.avgj = sortert(S.avgj);
    if (lager !== "av") ko[a.id] = a;
    lagre(); sendKo();
  }
  function lagerTekst() {
    var n = Object.keys(ko).length;
    return lager === "av" ? t("lager_av") : feilet ? t("lager_feil", { n: n }) : lager === "venter" ? t("lager_venter") : n ? t("lager_sender", { n: n }) : t("lager_ok");
  }
  function visLager() { var e = document.getElementById("lager"); if (e) e.textContent = lagerTekst(); }
  function lagerlinje() { return h("p", { id: "lager", role: "status", class: "nivaa" }, lagerTekst()); }

  // ---------- små hjelpere ----------
  function t(k, v) {
    var s = D.ui[k] ? D.ui[k][UIPLASS[S.spraak]] : k;
    return v ? s.replace(/\{(\w+)\}/g, function (_, n) { return v[n]; }) : s;
  }
  // Titler og modellnavn står på norsk i dataene. Faste ord i dem byttes ut når siden vises.
  function titt(x) {
    if (S.spraak === "no") return x;
    return D.ord.reduce(function (a, r) { return bytt(a, r[0], r[UIPLASS[S.spraak]]); }, x);
  }
  function bytt(a, fra, til) {
    var ut = "", i;
    while ((i = a.indexOf(fra)) >= 0) {
      var hel = !/[\wæøåÆØÅ-]/.test(a.charAt(i - 1)) && !/[\wæøåÆØÅ-]/.test(a.charAt(i + fra.length));
      ut += a.slice(0, i) + (hel ? til : fra); a = a.slice(i + fra.length);
    }
    return ut + a;
  }
  function o(x) { return x ? x[S.spraak] || x.no : ""; }
  function legg(n, barn) {
    barn.forEach(function (b) {
      if (b === null || b === undefined || b === false || b === "") return;
      if (Array.isArray(b)) legg(n, b);
      else n.appendChild(b.nodeType ? b : document.createTextNode(String(b)));
    });
    return n;
  }
  function h(tag, a) {
    var n = document.createElement(tag);
    Object.keys(a || {}).forEach(function (k) {
      var v = a[k];
      if (v === null || v === undefined || v === false) return;
      if (k.slice(0, 2) === "on") n.addEventListener(k.slice(2), v);
      else if (k === "value" || k === "checked") n[k] = v;
      else n.setAttribute(k, v === true ? "" : v);
    });
    return legg(n, Array.prototype.slice.call(arguments, 2));
  }
  function s(tag, a) {
    var n = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(a || {}).forEach(function (k) { n.setAttribute(k, a[k]); });
    return legg(n, Array.prototype.slice.call(arguments, 2));
  }
  function trygUrl(u) { return /^https?:\/\//i.test(u || ""); }
  function ut(u, tekst, status) {
    if (!trygUrl(u)) return h("span", {}, tekst);
    return [h("a", { href: u, target: "_blank", rel: "noopener noreferrer", "data-link-type": "external" }, tekst), " ", h("span", { class: "nivaa" }, t("st_" + status))];
  }
  function inn(hash, tekst, a) { return h("a", Object.assign({ href: "#" + hash, "data-link-type": "internal" }, a || {}), tekst); }
  function navn(m) { return titt((m.id === "japansk-ha-1" ? "" : m.merke + " ") + m.modell); }
  function idag() { var d = new Date(); return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); }
  function tydelig(k) { return S.avgj[k.id] ? S.avgj[k.id].status : k.status; }
  function gammel(k) {
    if (!k.kontrollert_dato) return false;
    var g = new Date(k.kontrollert_dato + "T12:00:00"); g.setMonth(g.getMonth() + 24); return g < new Date();
  }
  function si(tekst) {
    var m = document.getElementById("melding"); m.textContent = tekst;
    clearTimeout(si.t); si.t = setTimeout(function () { m.textContent = ""; }, 3500);
  }
  function lastNed(fil, tekst, type) {
    var u = URL.createObjectURL(new Blob([tekst], { type: type + ";charset=utf-8" }));
    var a = h("a", { href: u, download: fil }); document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(u); }, 1000);
  }
  function kopier(tekst) {
    function reserve() {
      var f = h("textarea", { value: tekst, readonly: true, "aria-hidden": "true" }); document.body.appendChild(f); f.select();
      var ok = false; try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      f.remove(); si(t(ok ? "kopiert" : "ikke_kopiert"));
    }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(tekst).then(function () { si(t("kopiert")); }, reserve);
    else reserve();
  }
  function eksportknapp(format, fil, lag, type) {
    return INNEBYGD ? h("button", { type: "button", onclick: function () { kopier(lag()); } }, t("kopier", { f: format }))
      : h("button", { type: "button", onclick: function () { lastNed(fil, lag(), type); } }, t("last_ned", { f: format }));
  }

  // ---------- eksport ----------
  function csvCelle(v) {
    var x = v === null || v === undefined ? "" : String(v);
    if (typeof v !== "number" && /^[=+\-@\t\r]/.test(x)) x = "'" + x;
    return '"' + x.replace(/"/g, '""') + '"';
  }
  function csv(ms) {
    var f = ["id", "merke", "modell", "klasse", "aar_fra", "aar_til", "dato_presisjon", "stingtype", "drivverk", "spolesystem", "naalesystem", "naal_flat_side"];
    var r = [f.concat(["nivaa_aar", "nivaa_naal", "kildenumre", "sikkerhet"]).map(csvCelle).join(",")];
    ms.forEach(function (m) {
      r.push(f.map(function (k) { return csvCelle(Array.isArray(m[k]) ? m[k].join("; ") : m[k]); })
        .concat([m.belegg.aar, m.belegg.naal].map(function (b) { return csvCelle(b ? niv(b) : ""); }), csvCelle(brukteKilder(m).map(function (k) { return k.nr; }).join("; ")), csvCelle(D.sikkerhet.stoppregel.map(o).join(" "))).join(","));
    });
    return "\ufeff" + r.join("\r\n") + "\r\n";
  }
  function brukteKilder(m) {
    var i = {}; Object.keys(m.belegg).forEach(function (k) { m.belegg[k].kilder.forEach(function (x) { i[x] = 1; }); });
    return D.kilder.filter(function (k) { return i[k.id]; });
  }
  function json(ms) {
    var k = {}; ms.forEach(function (m) { brukteKilder(m).forEach(function (x) { k[x.id] = x; }); });
    return JSON.stringify({ prosjekt: "UrticaOpenSewingMachines", versjon: D.versjon, stoppregel: D.sikkerhet.stoppregel, ansvar: D.sikkerhet.ansvar, maskiner: ms, sources: Object.keys(k).map(function (i) { return k[i]; }) }, null, 2);
  }
  function mdTekst(x) { return String(x).replace(/([\\`*_\[\]<>#|])/g, "\\$1"); }
  function markdown(m) {
    var q = JSON.stringify, r = ["---"];
    ["id", "merke", "modell", "klasse", "aar_fra", "aar_til", "dato_presisjon", "stingtype", "drivverk", "betjening", "gripertype", "spolesystem", "naalesystem"].forEach(function (k) { r.push(k + ": " + q(m[k])); });
    r.push("belegg:"); Object.keys(m.belegg).forEach(function (k) { r.push("  " + k + ": " + q(niv(m.belegg[k]))); });
    if (S.teknisk) r.push("sources:");
    if (S.teknisk) brukteKilder(m).forEach(function (k) {
      r.push("  - nr: " + k.nr, "    id: " + q(k.id), "    originalsprak: " + q(k.originalsprak));
      ["tittel", "url", "ressurstype", "lenkestatus", "kontrollert_dato", "sosial_kilde"].forEach(function (f) { r.push("    " + f + ": " + q(k[f])); });
      r.push("    status: " + q(tydelig(k)), "    rettigheter: " + q(k.rettigheter.status), "    hva_kilden_skrev: " + q(o(k.hva_kilden_skrev)));
    });
    r.push("---", "", "# " + mdTekst(navn(m)), "", mdTekst(o(m.kjennetegn)), "", "## " + t("stopp"), "");
    D.sikkerhet.stoppregel.forEach(function (x, i) { r.push(i + 1 + ". " + mdTekst(o(x))); });
    ["historie", "spesielt"].forEach(function (d) {
      var a = avsnitt(m, d); if (a.length) r.push("", "## " + t("o_" + d), "", a.map(function (x) { return mdTekst(o(x.tekst)) + (S.teknisk ? x.kilder.map(function (i) { return " (" + kilde[i].nr + ")"; }).join("") : ""); }).join("\n\n"));
    });
    r.push("", "## " + t("opplysninger"), "");
    Object.keys(m.belegg).forEach(function (k) {
      var b = m.belegg[k]; r.push("- **" + t("f_" + k) + ":** " + mdTekst(o(b.tekst)) + (S.teknisk ? b.kilder.map(function (i) { return " (" + kilde[i].nr + ")"; }).join("") : niv(b) === "trenger_kilde" ? " (" + t("ikke_bekreftet").toLowerCase() + ")" : "") + (b.merknad ? ". " + mdTekst(o(b.merknad)) : ""));
    });
    var sl = m.samme_plattform_som.concat(m.klon_av ? [m.klon_av] : []);
    if (sl.length) { r.push("", "## " + t("tilhorer"), ""); sl.forEach(function (i) { r.push("- [[" + i + "]]"); }); }
    r.push("", "## " + t("lisens"), "", mdTekst(o(D.sikkerhet.ansvar)), "");
    return r.join("\n");
  }

  // ---------- tegning ----------
  // Modeller med egen tegning får den. Resten får prinsippskissen, med kortnavnet på armen.
  function modelltegning(m) {
    var x = D.tegninger.modeller[m.id];
    if (!x) return tegning(m.arm, m.drivverk, false, D.tegninger.kortnavn[m.id] || m.klasse);
    var v = document.importNode(new DOMParser().parseFromString(x.svg, "image/svg+xml").documentElement, true);
    v.setAttribute("class", "modell"); v.setAttribute("role", "img"); v.setAttribute("aria-label", t("tegning_av", { m: navn(m) }));
    return v;
  }
  function tegningstekst(m) {
    var x = D.tegninger.modeller[m.id];
    if (!x) return [t("tegning"), m.arm === "ukjent" ? " " + t("arm_ukjent") : ""];
    return [t(x.farge_kjent ? "tegning_modell" : "tegning_uten_farge"), x.merknad ? " " + o(x.merknad) : ""];
  }
  function tegning(arm, driv, stor, kort) {
    var fri = arm === "friarm", v = s("svg", { viewBox: stor ? "0 0 640 400" : "60 40 520 330", role: "img", "aria-label": t("tegning") });
    function p(d, c) { v.appendChild(s("path", { d: d, class: c })); }
    function r(x, y, w, hh, c, rx) { v.appendChild(s("rect", { x: x, y: y, width: w, height: hh, class: c, rx: rx || 0 })); }
    function c(x, y, ra, k) { v.appendChild(s("circle", { cx: x, cy: y, r: ra, class: k })); }
    if (fri) { p("M150 262H440V312H168Q150 312 150 294Z", "kropp"); p("M160 296H440V312H168Q160 308 160 296Z", "skygge"); r(300, 312, 230, 22, "skygge", 6); }
    else { r(110, 288, 440, 28, "tre", 4); r(110, 306, 440, 28, "tremoerk", 4); r(124, 268, 412, 22, "kropp", 5); }
    p("M120 100Q120 78 146 78H474Q516 78 516 124V" + (fri ? 318 : 270) + "H402V200Q402 168 370 168H206V188Q206 202 192 202H138Q120 202 120 184Z", "kropp");
    p("M402 200Q402 168 370 168H206V154H380Q418 154 418 200V" + (fri ? 318 : 270) + "H402Z", "skygge");
    p("M146 78H474Q492 78 502 90H138Q134 82 146 78Z", "lys");
    r(152, 202, 14, 34, "staal", 2); r(157, 236, 4, fri ? 26 : 30, "staal"); p("M146 " + (fri ? 256 : 262) + "H176V" + (fri ? 262 : 268) + "H140Z", "staal");
    c(232, 122, 14, "staal"); c(232, 122, 6, "moerk"); c(452, 214, 17, "staal"); c(452, 214, 7, "moerk");
    r(316, 48, 5, 30, "staal"); r(306, 38, 25, 34, "lys", 3); r(302, 34, 33, 6, "tre", 2); r(302, 70, 33, 6, "tre", 2);
    r(516, 128, 16, 26, "staal"); r(532, 92, 22, 98, "moerk", 9); r(537, 98, 6, 86, "staal", 3);
    if (driv.indexOf("haandsveiv") >= 0) { p("M552 134H590V182H578V146H552Z", "staal"); r(572, 178, 24, 40, "tre", 8); }
    else if (driv.indexOf("ekstern_motor") >= 0) { r(508, 206, 64, 42, "moerk", 12); r(538, 184, 8, 26, "staal"); }
    c(158, fri ? 288 : 279, fri ? 12 : 7, "staal");
    if (kort) v.appendChild(s("text", { x: 326, y: 134, "text-anchor": "middle", class: "kort", "font-size": Math.min(42, 150 / (0.6 * kort.length)) }, kort));
    if (stor) {
      [[556, 100, 596, 60, "t_hjul", 640, 48, "end"], [157, 226, 84, 240, "t_naal", 34, 245, "start"], [150, 292, 92, 330, "t_spole", 30, 348, "start"], [280, 300, 262, 352, "t_friarm", 230, 374, "start"]].forEach(function (x) {
        v.appendChild(s("path", { d: "M" + x[0] + " " + x[1] + "L" + x[2] + " " + x[3], class: "ln" }));
        v.appendChild(s("text", { x: x[5], y: x[6], "text-anchor": x[7] }, t(x[4])));
      });
    }
    return v;
  }

  // ---------- søk ----------
  function norm(x) { return String(x).toLowerCase().replace(/ø/g, "o").replace(/æ/g, "ae").replace(/ß/g, "ss").replace(/ł/g, "l").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/\s*\/\s*/g, "/").replace(/[^a-z0-9/\-]+/g, " ").trim(); }
  var varianter = [];
  D.ordliste.forEach(function (g) {
    var u = {}; SPRAAK.concat(["de"]).forEach(function (k) { u[norm(g[k])] = 1; }); g.synonymer.forEach(function (x) { u[norm(x)] = 1; }); u[g.id] = 1;
    Object.keys(u).forEach(function (x) { varianter.push([x, g.id]); });
  });
  varianter.sort(function (a, b) { return b[0].length - a[0].length; });
  function kanon(x) {
    var u = " " + norm(x) + " ";
    varianter.forEach(function (v) { u = u.split(" " + v[0] + " ").join(" §" + v[1] + " "); });
    return u.trim();
  }
  function indeks(tekst) { return " " + norm(tekst) + " " + kanon(tekst) + " "; }
  function finnes(ix, q) {
    var r = norm(q); if (!r) return true;
    return kanon(q).split(" ").every(function (o1) { return ix.indexOf(o1.charAt(0) === "§" ? " " + o1 + " " : o1) >= 0; }) || ix.indexOf(r) >= 0;
  }
  function alle(x) { return SPRAAK.map(function (k) { return x[k]; }); }
  D.maskiner.forEach(function (m) {
    var d = [m.id, m.merke, m.modell, m.klasse, m.undermerker.join(" "), m.stingtype.join(" "), m.drivverk.join(" "), m.naalesystem].concat(alle(m.kjennetegn));
    Object.keys(m.belegg).forEach(function (k) { d = d.concat(alle(m.belegg[k].tekst)); });
    m.stingtype.concat(m.drivverk).forEach(function (x) { ["st_", "d_"].forEach(function (p) { if (D.ui[p + x]) d.push(D.ui[p + x].join(" ")); }); });
    ["historie", "spesielt"].forEach(function (k) { avsnitt(m, k).forEach(function (x) { d = d.concat(alle(x.tekst)); }); });
    m._ix = d.map(indeks).join(" ");
    m._navn = indeks(navn(m));
  });
  function harDriv(m, d) { return d === "motor" ? m.drivverk.some(function (x) { return /motor/.test(x); }) : m.drivverk.indexOf(d) >= 0; }
  function utvalg() {
    return D.maskiner.filter(function (m) {
      return finnes(m._ix, sok.q) && (!sok.merke || m.merke === sok.merke) && (!sok.drivverk || harDriv(m, sok.drivverk)) &&
        (!sok.spolesystem || m.spolesystem === sok.spolesystem) && (!sok.stingtype || m.stingtype.indexOf(sok.stingtype) >= 0) &&
        (!sok.fra || ((m.aar_til || m.aar_fra) !== null && (m.aar_til || m.aar_fra) >= +sok.fra)) && (!sok.til || (m.aar_fra !== null && m.aar_fra <= +sok.til));
    }).sort(function (a, c) { return sok.q ? finnes(c._navn, sok.q) - finnes(a._navn, sok.q) : 0; }); // treff i navnet først
  }
  function uten(m) { var k = Object.assign({}, m); delete k._ix; delete k._navn; return k; }

  // ---------- felles deler ----------
  // Oppsummeringer regnes ut fra dataene hver gang siden tegnes, og skrives aldri for hånd.
  function oppsummering(linjer) {
    return h("div", { class: "resultat", id: "oppsummering" }, h("h2", {}, t("oppsummert")), h("ul", {}, linjer.filter(Boolean).map(function (x) { return h("li", {}, x); })));
  }
  function tell(l1, f) { var u = {}; l1.forEach(function (x) { var k = f(x); u[k] = (u[k] || 0) + 1; }); return u; }
  function ramse(u, navnpaa) { return Object.keys(u).sort(function (a, b) { return u[b] - u[a] || a.localeCompare(b); }).map(function (k) { return navnpaa(k) + " " + u[k]; }).join(", "); }
  function vurdert() { var u = tell(D.kilder, tydelig); return t("os_vurdert", { a: u.approved || 0, r: u.rejected || 0, u: u.unchecked || 0, n: D.kilder.length }); }
  // På mobil, og for maskiner uten motor, vises det farligste i en kort tekst. Resten ligger bak knappen, og skrives alltid ut.
  function stoppregel(m) {
    if (UTKAST) return h("section", { class: "stopp", "aria-labelledby": "stopp-t" }, h("h2", { id: "stopp-t" }, t("stopp")), D.sikkerhet.stoppregel.map(function (x) { return h("p", {}, o(x)); }));
    var uten = !!m && m.drivverk.length > 0 && !m.drivverk.some(function (x) { return /motor/.test(x); });
    var knapp = h("button", { type: "button", class: "flere", "aria-expanded": "false", onclick: function () {
      var aapen = boks.classList.toggle("apen"); knapp.setAttribute("aria-expanded", String(aapen)); knapp.textContent = t(aapen ? "stopp_faerre" : "stopp_alle");
    } }, t("stopp_alle"));
    var boks = h("section", { class: "stopp" + (uten ? " kompakt" : ""), "aria-labelledby": "stopp-t" }, h("h2", { id: "stopp-t" }, t(uten ? "stopp_uten" : "stopp")), h("p", { class: "kort" }, t("stopp_kort")), h("p", { class: "hvem" }, t("stopp_mk")),
      h("ol", {}, D.sikkerhet.stoppregel.map(function (x) { return h("li", {}, o(x)); })), knapp);
    return boks;
  }
  function side() { return h("section", { class: "side" }, h("div", { class: "bredde" }, Array.prototype.slice.call(arguments))); }
  function maskinliste(ms) {
    return h("ul", { class: "liste maskiner" }, ms.map(function (m) {
      return h("li", {}, h("div", { "aria-hidden": "true" }, modelltegning(m)), h("div", {}, inn("maskin-" + m.id, navn(m)), h("p", {}, m.belegg.aar ? o(m.belegg.aar.tekst) : ""), h("p", {}, o(m.kjennetegn))));
    }));
  }
  // Nivået følger avgjørelsene om kildene, så en godkjenning synes på maskinsidene med en gang.
  function gyldige(b) { return b.kilder.filter(function (i) { return tydelig(kilde[i]) !== "rejected"; }); }
  function niv(b) {
    var g = gyldige(b);
    return !g.length ? "trenger_kilde" : g.some(function (i) { return tydelig(kilde[i]) === "approved"; }) ? "bekreftet" : "kildebelagt_utkast";
  }
  function nivaa(b) {
    if (!S.teknisk) return niv(b) === "trenger_kilde" ? h("span", { class: "nivaa mangler" }, t("ikke_bekreftet")) : null;
    return h("span", { class: "nivaa" + (niv(b) === "trenger_kilde" ? " mangler" : "") }, t("n_" + niv(b)));
  }
  function spraakene(k) { return k.originalsprak.split(", ").map(function (x) { return t("spr_" + x); }).join(", ").replace(/, ([^,]*)$/, " " + t("og") + " $1"); }
  function nrLenke(k) { return inn("kilde-" + k.nr, "(" + k.nr + ")", { class: "nr", "aria-label": t("kilde") + " " + k.nr + ": " + titt(k.tittel) }); }
  // Kildenumre vises bare i avansert visning.
  function numre(b) { return S.teknisk ? b.kilder.map(function (i) { return kilde[i]; }).sort(function (a, c) { return a.nr - c.nr; }).map(function (k) { return [" ", nrLenke(k)]; }) : null; }
  function visningsvalg(id) {
    return h("div", { class: "rad visning", role: "group", "aria-label": t("visning") }, [false, true].map(function (v) {
      return h("button", { type: "button", id: id + "-" + v, "aria-pressed": String(S.teknisk === v), onclick: function () { S.teknisk = v; lagre(); tegn(id + "-" + v); } }, t(v ? "teknisk" : "enkel"));
    }));
  }
  function punkter(l) {
    return h("ul", {}, l.map(function (x) {
      return h("li", {}, x.problem ? h("strong", {}, o(x.problem) + ". ") : null, o(x.tekst), numre(x), niv(x) === "trenger_kilde" ? [" ", nivaa(x)] : null);
    }));
  }
  function velger(id, etikett, verdi, valg, endre) {
    return h("label", { class: "felt", for: id }, h("span", {}, etikett), h("select", { id: id, onchange: function (e) { endre(e.target.value); } },
      valg.map(function (v) { return h("option", { value: v[0], selected: v[0] === verdi }, v[1]); })));
  }
  function sporsmal(id, tekst, valg, svar, sett) {
    return h("fieldset", { class: "spm" }, h("legend", {}, tekst), h("div", { class: "rad" }, valg.map(function (v) {
      return h("button", { type: "button", id: id + "-" + v[0], "aria-pressed": String(svar === v[0]), onclick: function () { sett(svar === v[0] ? "" : v[0]); } }, v[1]);
    })));
  }

  // ---------- sider ----------
  function forside() {
    return [h("section", { class: "toppfelt forside" }, h("div", { class: "bredde" },
      h("div", { class: "tekst" }, h("h1", {}, t("tittel")), h("p", {}, t("ingress")),
        h("div", { class: "valg" }, ["finn", "trygg", "sok"].filter(function (k) { return SIDER[k]; }).map(function (k) { return inn(k, [h("b", {}, t(k)), t(k + "_u")]); }))),
      tegning("friarm", ["ekstern_motor"], true))),
    side(h("h2", {}, t("driv_velg")), h("div", { class: "rad", id: "drivvalg" }, ["treadle", "haandsveiv", "motor"].map(function (k) {
      return h("button", { type: "button", onclick: function () { sok = tomtSok(); sok.drivverk = k; sok.vis = true; location.hash = "sok"; } }, t("driv_" + k + "_k") + " (" + D.maskiner.filter(function (m) { return harDriv(m, k); }).length + ")");
    })), h("h2", {}, t("maskinene")), h("p", { id: "os-maskiner" }, t("os_maskiner", { n: D.maskiner.length }) + ramse(tell(D.maskiner, function (m) { return m.id === "japansk-ha-1" ? "–" : m.merke; }), function (x) { return x === "–" ? t("os_kopier") : x; }) + "."), maskinliste(D.maskiner), h("p", { class: "nivaa" }, t("tegning")))];
  }

  // Merkemenyen lages av maskindataene, så nye merker og modeller kommer med av seg selv.
  function merkeFor(m) { return m.id === "japansk-ha-1" ? t("os_kopier_t") : m.merke; }
  function merkeId(m) { return "merke-" + norm(m.merke).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); }
  function merkene() {
    var u = {}; D.maskiner.forEach(function (m) { var i = merkeId(m); (u[i] = u[i] || { id: i, navn: merkeFor(m), ms: [] }).ms.push(m); });
    return Object.keys(u).map(function (i) { u[i].ms.sort(function (a, c) { return navn(a).localeCompare(navn(c), S.spraak, { numeric: true }); }); return u[i]; }).sort(function (a, c) { return a.navn.localeCompare(c.navn, S.spraak); });
  }
  function merkeside(id) {
    var alle = merkene(), valgt = alle.filter(function (x) { return x.id === id; })[0];
    return side(h("h1", {}, t("merker")), h("p", {}, t("merker_i", { n: alle.length, m: D.maskiner.length })), h("p", {}, t("mange_folk")),
      h("nav", { class: "faner merker", "aria-label": t("merker") }, inn("merker", t("alle") + " (" + D.maskiner.length + ")", valgt ? {} : { "aria-current": "page" }),
        alle.map(function (x) { return inn(x.id, x.navn + " (" + x.ms.length + ")", x === valgt ? { "aria-current": "page" } : {}); })),
      (valgt ? [valgt] : alle).map(function (x) { return [h("h2", {}, x.navn), maskinliste(x.ms), fabrikken(x), manglende(x)]; }));
  }
  // Gründer, firma og arbeidere. Avsnittene vises først når alle kildene er godkjent.
  function fabrikken(x) {
    var alle = ((D.merker || {})[x.ms[0].merke] || {}).fabrikk || [];
    var klare = alle.filter(function (y) { return y.kilder.every(function (i) { return tydelig(kilde[i]) === "approved"; }); });
    var usjekket = S.teknisk ? D.kilder.filter(function (k) { return tydelig(k) === "unchecked" && alle.some(function (y) { return y.kilder.indexOf(k.id) >= 0; }); }) : [];
    if (!klare.length && !usjekket.length) return null;
    return h("div", { class: "omtale fabrikk" }, h("h3", {}, t("fabrikken")), klare.map(function (y) { return h("p", {}, o(y.tekst), numre(y)); }),
      usjekket.length ? h("p", { class: "nivaa" }, t(klare.length ? "o_mer" : "o_klar"), usjekket.map(function (k) { return [" ", nrLenke(k)]; })) : null);
  }
  // Modeller vi vet om, men ikke har gode nok opplysninger om til å lage en egen side.
  function manglende(x) {
    var liste = ((D.merker || {})[x.ms[0].merke] || { mangler: [] }).mangler;
    if (!liste.length) return null;
    return h("details", { class: "manglende" }, h("summary", {}, t("modell_mangler", { n: liste.length })), h("p", {}, t("modell_mangler_i", { m: x.ms.length, n: liste.length })),
      h("ul", {}, liste.map(function (y) { return h("li", {}, x.navn + " " + titt(y.modell) + (y.aar ? ", " + y.aar : ""), numre(y)); })));
  }

  function sokeside() {
    var resultat = h("div", { id: "resultat" });
    function vis() {
      var ms = utvalg(), ord = sok.q ? D.ordliste.filter(function (g) { return finnes(indeks([g.no, g.da, g.sv, g.en, g.de].concat(g.synonymer).join(" | ")), sok.q); }) : [];
      var ks = sok.q && S.teknisk ? D.kilder.filter(function (k) { return finnes(indeks([k.tittel, k.utgiver, titt(k.tittel)].join(" ")), sok.q); }) : [];
      resultat.textContent = "";
      legg(resultat, [h("p", { "aria-live": "polite", id: "antall" }, ms.length === 1 ? t("treff1") : t("treff", { n: ms.length })), ms.length ? maskinliste(ms) : h("p", {}, t("ingen_treff")),
        ms.length && S.teknisk ? h("div", { class: "rad" }, eksportknapp("JSON", "symaskiner.json", function () { return json(ms.map(uten)); }, "application/json"), eksportknapp("CSV", "symaskiner.csv", function () { return csv(ms); }, "text/csv")) : null,
        ord.length ? [h("h2", {}, t("i_ordliste")), h("ul", {}, ord.map(function (g) { return h("li", {}, inn("ordliste", g[S.spraak]), ": ", o(g.forklaring)); }))] : null,
        ks.length ? [h("h2", {}, t("i_kilder")), h("ul", {}, ks.map(function (k) { return h("li", {}, nrLenke(k), " ", titt(k.tittel), ", ", titt(k.utgiver), " (", spraakene(k), ")"); }))] : null]);
    }
    function unike(f) { var u = {}; D.maskiner.forEach(function (m) { [].concat(m[f]).forEach(function (x) { if (x) u[x] = 1; }); }); return Object.keys(u).sort(); }
    function sett(k) { return function (v) { sok[k] = v; vis(); }; }
    function aar(id, k) { return h("label", { class: "felt", for: id }, h("span", {}, t(k)), h("input", { type: "number", id: id, min: 1850, max: 2000, value: sok[id], oninput: function (e) { sok[id] = e.target.value; vis(); } })); }
    var alle = [["", t("alle")]];
    vis();
    return side(h("h1", {}, t("sok")), h("div", { class: "sokerad" },
      h("label", { class: "felt", for: "q" }, h("span", {}, t("sokefelt")), h("input", { type: "search", id: "q", value: sok.q, maxlength: 100, autocomplete: "off", oninput: function (e) { sok.q = e.target.value; vis(); } })),
      h("button", { type: "button", id: "filterknapp", "aria-expanded": String(sok.vis), onclick: function () { sok.vis = !sok.vis; tegn("filterknapp"); } }, t(sok.vis ? "skjul_filtre" : "vis_filtre")),
      h("button", { type: "button", id: "tilfeldig", onclick: function () { var ms = utvalg(); if (ms.length) location.hash = "maskin-" + ms[Math.floor(Math.random() * ms.length)].id; } }, t("tilfeldig"))),
    sok.vis ? h("div", { class: "filtre" },
      velger("f-merke", t("merke"), sok.merke, alle.concat(unike("merke").map(function (x) { return [x, x]; })), sett("merke")),
      velger("f-driv", t("f_drivverk"), sok.drivverk, alle.concat(["treadle", "haandsveiv", "motor", "ekstern_motor", "integrert_motor"].map(function (x) { return [x, t("d_" + x)]; })), sett("drivverk")),
      velger("f-spole", t("spolesystem"), sok.spolesystem, alle.concat(unike("spolesystem").map(function (x) { return [x, x === "elna" ? "Elna" : t("klasse_n", { n: x })]; })), sett("spolesystem")),
      velger("f-sting", t("f_sting"), sok.stingtype, alle.concat(unike("stingtype").map(function (x) { return [x, t("st_" + x)]; })), sett("stingtype")),
      aar("fra", "aar_fra"), aar("til", "aar_til"),
      h("button", { type: "button", id: "nullstill", onclick: function () { sok = tomtSok(); sok.vis = true; tegn("nullstill"); } }, t("nullstill"))) : null, resultat);
  }

  // Omtalen bygger bare på godkjente kilder. Angres en godkjenning, forsvinner avsnittet.
  function avsnitt(m, del) { return m.omtale[del].filter(function (x) { return x.kilder.every(function (i) { return tydelig(kilde[i]) === "approved"; }); }); }
  function omtale(m) {
    var hist = avsnitt(m, "historie"), spes = avsnitt(m, "spesielt");
    // Avsnitt som er skrevet, men venter på at noen av kildene skal bli sjekket.
    var alle = m.omtale.historie.concat(m.omtale.spesielt), venter = alle.filter(function (x) {
      var st = x.kilder.map(function (i) { return tydelig(kilde[i]); });
      return st.indexOf("rejected") < 0 && st.indexOf("unchecked") >= 0;
    });
    var usjekket = (venter.length ? D.kilder.filter(function (k) { return venter.some(function (x) { return x.kilder.indexOf(k.id) >= 0; }); }) : brukteKilder(m)).filter(function (k) { return tydelig(k) === "unchecked"; });
    var mer = S.teknisk && usjekket.length, liste = mer ? usjekket.map(function (k) { return [" ", nrLenke(k)]; }) : null;
    return h("div", { class: "omtale" },
      hist.length ? [h("h2", {}, t("o_historie")), hist.map(function (x) { return h("p", {}, o(x.tekst), numre(x)); })] : null,
      spes.length ? [h("h2", {}, t("o_spesielt")), h("ul", {}, spes.map(function (x) { return h("li", {}, o(x.tekst), numre(x)); }))] : null,
      mer && venter.length ? h("p", { class: "nivaa" }, t(hist.length || spes.length ? "o_mer" : "o_klar"), liste)
        : hist.length ? null : h("p", { class: "nivaa" }, t(spes.length ? "o_uten_historie" : "o_uten"), mer ? [" " + t("o_sjekk"), liste] : null));
  }
  function maskinside(m) {
    var felt = Object.keys(m.belegg).filter(function (k) { return S.teknisk || ENKLE.indexOf(k) >= 0; });
    var slekt = m.samme_plattform_som.map(function (i) { return [t("plattform"), i]; }).concat(m.klon_av ? [[t("klone"), m.klon_av]] : []).concat(D.maskiner.filter(function (x) { return x.klon_av === m.id; }).map(function (x) { return [t("d_kopi"), x.id]; }));
    var driv = ["treadle", "haandsveiv"].filter(function (k) { return m.drivverk.indexOf(k) >= 0 && D.raad.driv[k].length; });
    return side(h("div", { class: "hode" }, h("div", {}, h("h1", {}, navn(m)), h("p", {}, o(m.kjennetegn))), h("figure", {}, modelltegning(m), h("figcaption", {}, tegningstekst(m)))),
      stoppregel(m),
      visningsvalg("vis"),
      omtale(m), h("p", {}, t("mange_kort") + " ", inn(merkeId(m), t("mange_les", { m: merkeFor(m) })), "."),
      h("div", { class: "kolonner" }, D.raad.start.length ? h("div", {}, h("h2", {}, t("start")), punkter(D.raad.start)) : null, D.raad.feil.length ? h("div", {}, h("h2", {}, t("feil")), punkter(D.raad.feil)) : null,
        driv.map(function (k) { return h("div", {}, h("h2", {}, t("driv_" + k)), punkter(D.raad.driv[k])); }),
        slekt.length ? h("div", {}, h("h2", {}, t("tilhorer")), h("ul", {}, slekt.map(function (x) { return h("li", {}, x[0] + ": ", inn("maskin-" + x[1], navn(maskin[x[1]]))); }))) : null),
      h("h2", {}, t("opplysninger")), !S.teknisk && felt.some(function (k) { return niv(m.belegg[k]) !== "bekreftet"; }) ? h("p", { class: "nivaa" }, t("ukontrollert")) : null,
      h("dl", { class: "fakta" }, felt.map(function (k) {
        var b = m.belegg[k];
        return h("div", {}, h("dt", {}, t("f_" + k)), h("dd", {}, o(b.tekst), numre(b), b.merknad ? h("span", { class: "merk" }, o(b.merknad)) : null,
          S.teknisk && b.kildemerknad ? h("span", { class: "merk" }, o(b.kildemerknad)) : null), h("dd", {}, nivaa(b)));
      })),
      h("div", { class: "skjul" }, h("h2", {}, t("salg_finn")), salgslenker(landene().slice(0, 3), salgsord(m)), h("p", {}, inn("salg-" + m.id, t("salg_flere")))),
      h("p", {}, o(D.sikkerhet.ansvar)),
      h("div", { class: "rad" }, INNEBYGD ? null : h("button", { type: "button", class: "hoved", onclick: function () { window.print(); } }, t("skriv_ut")),
        eksportknapp("Markdown", m.id + ".md", function () { return markdown(m); }, "text/markdown"),
        S.teknisk ? [eksportknapp("JSON", m.id + ".json", function () { return json([uten(m)]); }, "application/json"), eksportknapp("CSV", m.id + ".csv", function () { return csv([m]); }, "text/csv")] : null),
      S.teknisk ? [h("h2", {}, t("kildene_til")), h("ul", { class: "liste" }, brukteKilder(m).map(function (k) { return h("li", {}, nrLenke(k), " ", titt(k.tittel), ", ", titt(k.utgiver), " (", spraakene(k), ")"); }))] : null);
  }

  function finnside() {
    var ja = [["ja", t("ja")], ["nei", t("nei")]], vet = [["vet_ikke", t("vet_ikke")]];
    var merker = {}; D.maskiner.forEach(function (m) { if (m.id !== "japansk-ha-1") merker[m.merke] = 1; });
    var Q = [
      ["navn", Object.keys(merker).sort().map(function (x) { return [x, x === "Husqvarna" ? "Husqvarna / Viking" : x]; }).concat([["annet", t("annet_navn")]]), function (m, v) { return v === "annet" ? m.id === "japansk-ha-1" : m.merke === v; }],
      ["sting", ja, function (m, v) { return m.stingtype.length ? (m.stingtype.indexOf("zigzag") >= 0) === (v === "ja") : null; }],
      ["arm", [["friarm", t("a_friarm")], ["flat", t("a_flat")]], function (m, v) { return m.arm === "ukjent" ? null : m.arm === v; }],
      ["spole", [["ovenfra", t("s_ovenfra")], ["spolehus", t("s_spolehus")]], function (m, v) { return m.spoleplassering === "ukjent" ? null : m.spoleplassering === v; }],
      ["flat", ["venstre", "hoyre", "bak"].map(function (x) { return [x, t("v_" + x)]; }), function (m, v) { return m.naal_flat_side === "ukjent" ? null : m.naal_flat_side === v; }],
      ["driv", [["haandsveiv", t("d_haandsveiv")], ["treadle", t("d_treadle")], ["motor", t("motor")]], function (m, v) { return m.drivverk.length ? m.drivverk.some(function (d) { return v === "motor" ? /motor/.test(d) : d === v; }) : null; }],
      ["metall", ja, function (m, v) { var a = m.materiale.indexOf("aluminium") >= 0, j = m.materiale.indexOf("stopejern") >= 0; return a === j ? null : j === (v === "ja"); }]
    ];
    var aktive = Q.filter(function (q) { return finnSvar[q[0]] && finnSvar[q[0]] !== "vet_ikke"; });
    var treff = D.maskiner.map(function (m) {
      var r = { m: m, ja: 0, nei: [], ukjent: [] };
      aktive.forEach(function (q) { var x = q[2](m, finnSvar[q[0]]); if (x === null) r.ukjent.push(q[0]); else if (x) r.ja++; else r.nei.push(q[0]); });
      return r;
    }).filter(function (r) { return r.ja && r.nei.length <= 1; }).sort(function (a, b) { return a.nei.length - b.nei.length || b.ja - a.ja || a.m.id.localeCompare(b.m.id); });
    // Når noen passer helt, vises bare de som er nesten like gode.
    if (treff.length && !treff[0].nei.length) treff = treff.filter(function (r) { return !r.nei.length || r.ja >= treff[0].ja - 1; });
    treff = treff.slice(0, 6);
    function kort(l) { return l.map(function (k) { return t("k_" + k); }).join(", "); }
    var topp = treff.filter(function (r) { return treff[0] && !r.nei.length === !treff[0].nei.length; }).slice(0, 4), ulikt = [];
    if (topp.length > 1) ["aar", "sting", "arm", "spole", "naalretning", "drivverk"].forEach(function (k) {
      var u = {}; topp.forEach(function (r) { u[r.m.belegg[k] ? o(r.m.belegg[k].tekst) : ""] = 1; }); if (Object.keys(u).length > 1) ulikt.push(k);
    });
    var har15 = maskin["japansk-ha-1"] && maskin["singer-15-88-89"] && maskin["japansk-ha-1"].belegg.naalretning && maskin["singer-15-88-89"].belegg.naalretning;
    return side(h("h1", {}, t("finn")), h("p", {}, t("finn_i")),
      Q.map(function (q) { return sporsmal("finn-" + q[0], t("q_" + q[0]), q[1].concat(vet), finnSvar[q[0]] || "", function (v) { finnSvar[q[0]] = v; tegn("finn-" + q[0] + "-" + (v || q[1][0][0])); }); }),
      h("div", { class: "resultat", "aria-live": "polite" }, h("h2", {}, t("kandidater")),
        !aktive.length ? h("p", {}, t("svar_forst")) : !treff.length ? h("p", {}, t("ingen_treff_finn")) : treff.map(function (r) {
          return h("div", { class: "treff" }, h("h3", {}, inn("maskin-" + r.m.id, navn(r.m))), h("p", {}, t("passer", { a: r.ja, b: aktive.length })),
            r.nei.length ? h("p", {}, t("skiller") + ": " + kort(r.nei)) : null, r.ukjent.length ? h("p", {}, t("ukjent_her") + ": " + kort(r.ukjent)) : null);
        }), h("p", {}, t("bare_ti", { n: D.maskiner.length }))),
      ulikt.length ? [h("h2", {}, t("forskjell")), h("div", { class: "rull" }, tabell([t("maskin")].concat(ulikt.map(function (k) { return t("f_" + k); })), topp.map(function (r) {
        return [navn(r.m)].concat(ulikt.map(function (k) { return r.m.belegg[k] ? o(r.m.belegg[k].tekst) : "–"; }));
      })))] : null,
      har15 ? h("p", {}, t("forveksling")) : null,
      h("div", { class: "rad" }, h("button", { type: "button", id: "finn-nytt", onclick: function () { finnSvar = {}; tegn("finn-nytt"); } }, t("start_paa_nytt"))));
  }
  function tabell(hode, rader) {
    return h("table", { class: "stabel" }, h("thead", {}, h("tr", {}, hode.map(function (x) { return h("th", { scope: "col" }, x); }))),
      h("tbody", {}, rader.map(function (r) { return h("tr", {}, r.map(function (x, i) { return i ? h("td", { "data-l": hode[i] }, x) : h("th", { scope: "row" }, x); })); })));
  }

  function tryggside() {
    var valg = [["ja", t("ja")], ["nei", t("nei")], ["vet_ikke", t("vet_ikke")]];
    var qs = D.sjekkliste.sporsmal.filter(function (q) { return !q.strom || trygg.motor !== "nei"; });
    var daarlig = qs.filter(function (q) { var v = trygg.svar[q.id]; return v === q.farlig_svar || v === "vet_ikke"; });
    var mangler = qs.filter(function (q) { return !trygg.svar[q.id]; }).length + (trygg.motor ? 0 : 1);
    var strom = daarlig.some(function (q) { return q.strom; }) || trygg.motor === "vet_ikke";
    var tittel = strom ? t("r_stopp") : mangler ? t("r_mangler", { n: mangler }) : trygg.motor === "nei" ? t("r_mek") : t("r_ok");
    var linjer = daarlig.map(function (q) { return [o(q.sporsmal), trygg.svar[q.id] === "vet_ikke" ? t("r_vetikke") + " " + o(q.rad) : o(q.rad)]; });
    var slutt = !strom && !mangler && trygg.motor !== "nei" ? t("r_ok_t") : "", noe = trygg.motor || Object.keys(trygg.svar).length;
    function tekst() {
      return [t("trygg"), tittel].concat(linjer.map(function (l1) { return "- " + l1[0] + " " + l1[1]; }), slutt, trygg.grad >= 0 ? t("tilstand") + ": " + t("grad", { n: trygg.grad + 1 }) + ", " + o(D.sjekkliste.grader[trygg.grad]) : "", "", t("stopp") + ":", D.sikkerhet.stoppregel.map(function (x, i) { return i + 1 + ". " + o(x); }), "", o(D.sikkerhet.ansvar)).reduce(function (a, b) { return a.concat(b); }, []).filter(function (x, i, a) { return x || a[i - 1]; }).join("\n");
    }
    return side(h("h1", {}, t("trygg")), h("p", {}, t("trygg_i")), stoppregel(),
      sporsmal("tr-motor", t("har_motor"), valg, trygg.motor, function (v) { trygg.motor = v; tegn("tr-motor-" + (v || "ja")); }),
      qs.map(function (q) { return sporsmal("tr-" + q.id, o(q.sporsmal), valg, trygg.svar[q.id] || "", function (v) { if (v) trygg.svar[q.id] = v; else delete trygg.svar[q.id]; tegn("tr-" + q.id + "-" + (v || "ja")); }); }),
      h("div", { class: "resultat" + (strom ? " fare" : ""), "aria-live": "polite" }, noe ? [h("h2", {}, tittel), linjer.length ? h("ul", {}, linjer.map(function (l1) { return h("li", {}, h("strong", {}, l1[0]), " ", l1[1]); })) : null,
        strom && mangler ? h("p", {}, t("r_mangler", { n: mangler })) : null, slutt ? h("p", {}, slutt) : null] : h("p", {}, t("r_vent"))),
      h("h2", {}, t("tilstand")), h("p", {}, t("tilstand_i")),
      h("div", { class: "rad" }, D.sjekkliste.grader.map(function (g, i) { return h("button", { type: "button", id: "grad-" + i, "aria-pressed": String(trygg.grad === i), onclick: function () { trygg.grad = trygg.grad === i ? -1 : i; tegn("grad-" + i); } }, t("grad", { n: i + 1 }) + ": " + o(g)); })),
      h("div", { class: "rad" }, h("button", { type: "button", class: "hoved", onclick: function () { kopier(tekst()); } }, t("kopier_sjekk")), INNEBYGD ? null : h("button", { type: "button", onclick: function () { window.print(); } }, t("skriv_ut")),
        h("button", { type: "button", id: "tr-nytt", onclick: function () { trygg = { motor: "", svar: {}, grad: -1 }; tegn("tr-nytt"); } }, t("start_paa_nytt"))),
      h("p", {}, o(D.sikkerhet.ansvar)));
  }

  function raadside() {
    var r = D.raad;
    function blokk(tittel, l1) { return l1.length ? h("div", {}, h("h3", {}, tittel), punkter(l1)) : null; }
    return side(h("h1", {}, t("raad_t")), stoppregel(),
      h("div", { class: "kolonner" }, r.start.length ? h("div", {}, h("h2", {}, t("start")), punkter(r.start)) : null, r.feil.length ? h("div", {}, h("h2", {}, t("feil")), punkter(r.feil)) : null),
      h("h2", {}, t("olje")), h("div", { class: "kolonner" }, blokk(t("olje_bruk"), r.olje.bruk), blokk(t("olje_unngaa"), r.olje.unngaa), blokk(t("olje_brann"), r.olje.brann)),
      h("div", { class: "kolonner" }, blokk(t("driv_treadle"), r.driv.treadle), blokk(t("driv_haandsveiv"), r.driv.haandsveiv), h("div", {}, h("h3", {}, t("pedaler")), D.sikkerhet.dsb ? h("p", {}, o(D.sikkerhet.dsb)) : null, h("p", {}, o(D.sikkerhet.asbest)))),
      h("p", {}, o(D.sikkerhet.ansvar)));
  }
  function delerside() {
    var f = ["naal", "naalretning", "spole", "trykkfot"];
    return side(h("h1", {}, t("deler_t")), h("p", {}, t("deler_i")), h("div", { class: "rull" }, tabell([t("maskin")].concat(f.map(function (k) { return t("f_" + k); })), D.maskiner.map(function (m) {
      return [inn("maskin-" + m.id, navn(m))].concat(f.map(function (k) { var b = m.belegg[k]; return b ? h("span", {}, o(b.tekst), numre(b), niv(b) === "trenger_kilde" ? [" ", nivaa(b)] : null) : "–"; }));
    }))));
  }
  // Ordet på det valgte språket står øverst, så forklaringen, så ordet på de andre språkene.
  function ordlisteside() {
    var andre = SPRAAK.concat(["de"]).filter(function (k) { return k !== S.spraak; });
    return side(h("h1", {}, t("ordliste_t")), h("p", {}, t("ordliste_i")), h("div", { class: "ordliste" }, D.ordliste.slice().sort(function (a, b) { return a[S.spraak].localeCompare(b[S.spraak], S.spraak); }).map(function (g) {
      return h("section", { class: "ord", "aria-labelledby": "ord-" + g.id }, h("h2", { id: "ord-" + g.id }, g[S.spraak]), h("p", {}, o(g.forklaring)),
        h("ul", {}, andre.map(function (k) { return h("li", {}, h("span", { class: "nivaa", lang: k }, SPRAAKNAVN[k] + ": "), h("span", { lang: k }, g[k])); })));
    })));
  }

  // ---------- kilder og redaktørkø ----------
  function alleRaad() { return D.raad.start.concat(D.raad.feil, D.raad.olje.bruk, D.raad.olje.unngaa, D.raad.olje.brann, D.raad.driv.treadle, D.raad.driv.haandsveiv); }
  function brukt(id) {
    var r = D.maskiner.filter(function (m) { return brukteKilder(m).some(function (k) { return k.id === id; }); }).map(function (m) { return inn("maskin-" + m.id, navn(m)); });
    if (alleRaad().some(function (x) { return x.kilder.indexOf(id) >= 0; })) r.push(inn("raad", t("felles_raad")));
    merkene().forEach(function (x) { if ((((D.merker || {})[x.ms[0].merke] || {}).fabrikk || []).some(function (y) { return y.kilder.indexOf(id) >= 0; })) r.push(inn(x.id, x.navn)); });
    return r.reduce(function (a, b) { return a.concat(a.length ? [", ", b] : [b]); }, []);
  }
  function kildepost(k) {
    var st = tydelig(k), a = S.avgj[k.id], r = k.rettigheter;
    return h("details", { id: "kilde-" + k.nr, open: !!aapne[k.id] }, h("summary", {}, "(" + k.nr + ") " + t("st_" + st) + ". ", h("span", { class: "spr" }, t("spraak_paa", { s: spraakene(k) })), " " + titt(k.tittel) + ", " + titt(k.utgiver)), h("div", { class: "inni" },
      h("p", {}, ut(k.url, t("ty_" + k.ressurstype) + ": " + titt(k.tittel), st)), k.oppforing ? h("p", {}, ut(k.oppforing, t("oppforing"), st)) : null, k.ressurstype === "service_manual" ? h("p", {}, t("service_mk")) : null, k.tilgang ? h("p", {}, h("strong", {}, t("lest") + ": "), t("lest_" + k.tilgang), k.betalingsmur ? " " + t("betalingsmur") : "") : null, k.sosial_kilde ? h("p", {}, t("sosial")) : null,
      h("p", {}, h("strong", {}, t("kildespraak") + ": "), spraakene(k)),
      h("p", {}, h("strong", {}, t("skrev") + ": "), o(k.hva_kilden_skrev)),
      h("p", {}, h("strong", {}, t("rettigheter") + ": "), t("rt_" + r.status) + ". ", r.lisens ? r.lisens + ". " : "", o(r.begrunnelse)),
      h("p", {}, h("strong", {}, t("lenke") + ": "), t("l_" + k.lenkestatus), k.lenke_testet ? " (" + k.lenke_testet + ")" : ""),
      (a ? st !== "unchecked" : k.kontrollert_dato) ? h("p", {}, h("strong", {}, t("kontrollert") + ": "), a ? a.dato + " " + t("av") + " " + a.navn + (a.grunn ? ". " + a.grunn : "") : k.kontrollert_dato + " " + t("av") + " " + k.kontrollert_av, gammel(k) ? ". " + t("gammel") : "") : null,
      h("p", {}, h("strong", {}, t("brukt_i") + ": "), brukt(k.id))));
  }
  // Tar med gyldige poster og hopper over resten, så én feil aldri stopper de andre.
  function godeAvgj(l1) {
    var r = {}; (Array.isArray(l1) ? l1 : []).forEach(function (a) { try { Object.assign(r, rensAvgj([a])); } catch (e) { /* ugyldig post */ } });
    return r;
  }
  function rensAvgj(l1) {
    var r = {}; if (!Array.isArray(l1) || l1.length > 5000) throw new Error("liste");
    l1.forEach(function (a) {
      if (!a || !Object.prototype.hasOwnProperty.call(kilde, a.id) || ["approved", "rejected", "unchecked"].indexOf(a.status) < 0 || !/^\d{4}-\d\d-\d\d$/.test(a.dato) || typeof a.navn !== "string" || !a.navn.trim() || a.navn.length > 120 || typeof (a.grunn || "") !== "string" || (a.grunn || "").length > 500) throw new Error("post");
      var sj = {}; KRYSS.forEach(function (x) { sj[x] = !!(a.sjekket && a.sjekket[x] === true); });
      if (a.status === "approved" && !KRYSS.every(function (x) { return sj[x]; }) || a.status === "rejected" && !(a.grunn || "").trim()) throw new Error("post");
      r[a.id] = { id: a.id, status: a.status, navn: a.navn, dato: a.dato, grunn: a.grunn || "", sjekket: sj };
    });
    return r;
  }
  // Kvittering der kilden sto, så det synes at trykket virket.
  function kvittering(k) {
    return h("div", { class: "kvittering", id: "sist", tabindex: "-1" }, h("p", {}, "(" + k.nr + ") " + t(tydelig(k) === "approved" ? "kv_ok" : "kv_nei")), angreknapp(k));
  }
  function angreknapp(k) {
    return h("button", { type: "button", id: "k-" + k.id + "-angre", onclick: function () {
      sist = ""; avgjoer({ id: k.id, status: "unchecked", navn: S.navn || (S.avgj[k.id] ? S.avgj[k.id].navn : k.kontrollert_av), dato: idag(), grunn: "", sjekket: {} }); tegn("ko-type");
    } }, t("angre"));
  }
  function vurdering(k) {
    var n = "k-" + k.id, post = kildepost(k), kropp = post.lastChild, u = utkast[k.id] || (utkast[k.id] = { avvis: false, grunn: "" });
    post.open = !!aapne[k.id]; post.addEventListener("toggle", function () { aapne[k.id] = post.open; });
    if (tydelig(k) !== "unchecked") { legg(kropp, [angreknapp(k)]); return post; }
    var feil = h("p", { class: "feilmelding", role: "alert", id: n + "-feil" });
    var felt = h("input", { type: "text", id: n + "-navn", maxlength: 120, autocomplete: "name", value: S.navn, oninput: function (e) { S.navn = e.target.value; feil.textContent = ""; } });
    function avgjor(status, grunn) {
      var navn1 = felt.value.trim(), stopp = !navn1 ? "mangler_navn" : /\b(KI|AI|Claude|ChatGPT|GPT|Gemini|Copilot)\b/i.test(navn1) ? "ki_navn" : status === "rejected" && !grunn ? "mangler_grunn" : "";
      if (stopp) { feil.textContent = t(stopp); if (stopp !== "mangler_grunn") felt.focus(); return; }
      // Den som godkjenner, bekrefter de fem punktene som står over knappen.
      var sj = {}; KRYSS.forEach(function (x) { sj[x] = status === "approved"; });
      S.navn = navn1; delete utkast[k.id]; delete aapne[k.id]; sist = k.id;
      avgjoer({ id: k.id, status: status, navn: navn1, dato: idag(), grunn: grunn, sjekket: sj });
      tegn("sist");
    }
    legg(kropp, [h("h3", {}, t("vurder")), h("p", {}, t("bekrefter")), h("ul", {}, KRYSS.map(function (x) { return h("li", {}, t("c_" + x)); })),
      h("label", { class: "felt", for: n + "-navn" }, h("span", {}, t("ditt_navn")), felt), feil,
      h("div", { class: "rad" }, h("button", { type: "button", class: "hoved", id: n + "-ja", onclick: function () { avgjor("approved", ""); } }, t("godkjenn")),
        h("button", { type: "button", id: n + "-nei", "aria-expanded": String(u.avvis), onclick: function () { u.avvis = !u.avvis; aapne[k.id] = true; tegn(n + "-nei"); } }, t("avvis"))),
      u.avvis ? h("fieldset", { class: "avvis" }, h("legend", {}, t("hvorfor")), h("div", { class: "rad" }, ["fakta", "modell", "farlig", "rettigheter", "lenke"].map(function (g) {
        return h("button", { type: "button", onclick: function () { avgjor("rejected", t("av_" + g)); } }, t("av_" + g));
      })), h("label", { class: "felt", for: n + "-grunn" }, h("span", {}, t("annen_grunn")), h("input", { type: "text", id: n + "-grunn", maxlength: 500, value: u.grunn, oninput: function (e) { u.grunn = e.target.value; feil.textContent = ""; } })),
        h("button", { type: "button", id: n + "-send", onclick: function () { avgjor("rejected", u.grunn.trim()); } }, t("avvis_send"))) : null]);
    return post;
  }
  function gruppevalg(id) {
    return velger(id, t("type"), koFilter.type, [["", t("alle")]].concat(GRUPPER.filter(function (g) { return D.kilder.some(function (k) { return gruppe(k) === g; }); }).map(function (g) { return [String(g), t("g_" + g) + " (" + nrSerie(g) + ")"]; })), function (v) { koFilter.type = v; tegn(id); });
  }
  // Kilder viser det som ikke er sjekket. Sjekkede kilder ligger på Godkjent eller Avvist med samme nummer. I offentlig utgave er alt sjekket.
  function kilderside() {
    var alle = !REDAKTOR ? D.kilder : D.kilder.filter(function (k) { return tydelig(k) === "unchecked" || k.id === sist; });
    var grupper = GRUPPER.filter(function (g) { return !koFilter.type || koFilter.type === String(g); }).map(function (g) {
      var ks = alle.filter(function (k) { return gruppe(k) === g; });
      return ks.length ? [h("h2", {}, t("g_" + g), " ", h("span", { class: "serie" }, nrSerie(g))), ks.map(function (k) { return !REDAKTOR ? kildepost(k) : k.id === sist && tydelig(k) !== "unchecked" ? kvittering(k) : vurdering(k); })] : null;
    }).filter(Boolean);
    return side(faner("kilder"), h("h1", {}, t(REDAKTOR ? "kilder_t" : "kilder")), h("p", {}, t(REDAKTOR ? "ko_i" : "bekreft_i")),
      REDAKTOR ? lagerlinje() : null,
      oppsummering([vurdert(), t("os_typer") + ramse(tell(alle.filter(function (k) { return !REDAKTOR || tydelig(k) === "unchecked"; }), gruppe), function (g) { return t("g_" + g).toLowerCase(); }) + "."]),
      h("div", { class: "filtre" }, gruppevalg("ko-type")), REDAKTOR && lager === "av" ? h("div", { class: "rad" }, avgjKnapp(), hentfelt()) : null,
      grupper.length ? grupper : h("p", {}, t("ko_tom")), h("p", { class: "nivaa" }, t("kilder_i")));
  }
  function manglerside() {
    // Alt lages av dataene, så listen er alltid i takt med maskinkortene.
    var uten1 = [], svake = [], felt = {}, alle = 0;
    D.maskiner.forEach(function (m) {
      var a = [], b1 = [];
      Object.keys(m.belegg).forEach(function (k) {
        var b = m.belegg[k]; alle++;
        if (!gyldige(b).length) felt[k] = (felt[k] || 0) + 1;
        if (!gyldige(b).length) a.push(h("li", {}, h("strong", {}, t("f_" + k) + ": "), o(b.tekst)));
        else if (gyldige(b).length === 1 && gruppe(kilde[gyldige(b)[0]]) === 5) b1.push(h("li", {}, h("strong", {}, t("f_" + k) + ": "), o(b.tekst), numre(b)));
      });
      if (a.length) uten1.push([m, a]); if (b1.length) svake.push([m, b1]);
    });
    var raad = alleRaad().filter(function (x) { return !gyldige(x).length; });
    function antall(l1) { return l1.reduce(function (n, x) { return n + x[1].length; }, 0); }
    function liste(l1) { return l1.map(function (x) { return h("div", {}, h("h3", {}, inn("maskin-" + x[0].id, navn(x[0]))), h("ul", {}, x[1])); }); }
    return side(faner("mangler"), h("h1", {}, t("mangler_t")), h("p", {}, t("mangler_i")),
      oppsummering([t("os_mangler", { n: antall(uten1), alle: alle, m: uten1.length, mm: D.maskiner.length }), Object.keys(felt).length ? t("os_felt") + ramse(felt, function (k) { return t("f_" + k).toLowerCase(); }) + "." : "", t("os_svake", { n: antall(svake), m: svake.length }), raad.length ? t("os_raad", { n: raad.length }) : ""]),
      h("h2", { id: "mangler-antall" }, t("mangler_1", { n: antall(uten1) })), h("div", { class: "kolonner" }, liste(uten1)), raad.length ? [h("h2", {}, t("felles_raad") + ": " + raad.length),
        h("ul", {}, raad.map(function (x) { return h("li", {}, D.raad.olje.unngaa.indexOf(x) >= 0 ? h("strong", {}, t("olje_unngaa") + ": ") : null, x.problem ? h("strong", {}, o(x.problem) + ". ") : null, o(x.tekst)); }))] : null,
      h("h2", {}, t("mangler_2", { n: antall(svake) })), h("p", {}, t("mangler_2i")), h("div", { class: "kolonner" }, liste(svake)));
  }
  function medStatus(status) { return D.kilder.filter(function (k) { return tydelig(k) === status && (!koFilter.type || String(gruppe(k)) === koFilter.type); }); }
  function avgjKnapp() {
    function avgjFil() { return JSON.stringify({ type: "usm-avgjorelser", versjon: D.versjon, avgjorelser: avgjListe() }, null, 2); }
    return lager !== "av" || !avgjListe().length ? null : INNEBYGD ? h("button", { type: "button", onclick: function () { kopier(avgjFil()); } }, t("kopier_avgj")) : h("button", { type: "button", onclick: function () { lastNed("avgjorelser.json", avgjFil(), "application/json"); } }, t("last_avgj"));
  }
  // Alt om kilder ligger under ett menypunkt. Fanene står øverst på hver av undersidene.
  function manglerAntall() {
    return D.maskiner.reduce(function (n, m) { return n + Object.keys(m.belegg).filter(function (k) { return !gyldige(m.belegg[k]).length; }).length; }, 0);
  }
  function faner(her) {
    var u = tell(D.kilder, tydelig), antall = { kilder: REDAKTOR ? u.unchecked || 0 : D.kilder.length, godkjent: u.approved || 0, avvist: u.rejected || 0, mangler: manglerAntall() };
    return h("nav", { class: "faner", "aria-label": t("kilder") }, KILDESIDER.map(function (i) { return inn(i, t(i === "kilder" && !REDAKTOR ? "til_alle" : "til_" + i, { n: antall[i] }), i === her ? { "aria-current": "page" } : {}); }));
  }
  function statusside(status, navn1) {
    var ks = medStatus(status);
    return side(faner(navn1), h("h1", {}, t(navn1 + "_t")), h("p", {}, t(navn1 + "_i")), lagerlinje(), oppsummering([vurdert()]), h("div", { class: "filtre" }, gruppevalg("ko-type")),
      h("div", { class: "rad" }, avgjKnapp()), ks.length ? ks.map(vurdering) : h("p", {}, t(navn1 + "_ingen")));
  }
  function godkjentside() { return statusside("approved", "godkjent"); }
  function avvistside() { return statusside("rejected", "avvist"); }
  function hentfelt() {
    var fil = h("input", { type: "file", id: "avgj-fil", accept: ".json,application/json", onchange: function (e) {
      var f = e.target.files[0]; if (!f) return; if (f.size > 1000000) return si(t("feil_fil"));
      var r = new FileReader(); r.onerror = function () { si(t("feil_fil")); };
      r.onload = function () {
        try { var d = JSON.parse(r.result); if (d.type !== "usm-avgjorelser") throw new Error("type"); var a = rensAvgj(d.avgjorelser); Object.keys(a).forEach(function (i) { avgjoer(a[i]); }); tegn(); si(t("hentet", { n: Object.keys(a).length })); } catch (x) { si(t("feil_fil")); }
      }; r.readAsText(f);
    } });
    return h("label", { class: "felt", for: "avgj-fil" }, h("span", {}, t("hent_avgj")), fil);
  }

  function omside() {
    return side(h("h1", {}, t("om_t")), h("p", {}, t("om_1")), h("p", {}, t("om_uavh")), h("h2", {}, t("ki")), h("p", {}, t(REDAKTOR ? "om_ki" : "om_ki_off")), h("h2", {}, t("lisens")), h("p", {}, t("om_lisens")), h("p", {}, o(D.sikkerhet.ansvar)),
      h("h2", {}, t("personvern")), h("p", {}, t(lager === "av" ? "om_personvern" : "om_personvern_db")), h("h2", {}, t("om_retting")), h("p", {}, D.kontakt ? t("om_kontakt") + " " + D.kontakt : skjemaUrl() ? [t("om_skjema"), " ", inn("bidra", t("bidra"))] : t("om_ingen_kontakt")),
      h("h2", {}, t("innstillinger")), h("label", { class: "kryss", for: "slash" }, h("input", { type: "checkbox", id: "slash", checked: S.slash, onchange: function (e) { S.slash = e.target.checked; lagre(); } }), t("slash")), h("p", {}, t("slash_u")));
  }

  // ---------- bidra ----------
  // Selve skjemaet ligger hos en skjematjeneste. Siden her sender ingenting, og mottakerens adresse finnes ikke i filen.
  function skjemaUrl() { var u = D.innsending.skjema[S.spraak] || D.innsending.skjema.no; return /^https:\/\//.test(u) ? u : ""; }
  function bidraside() {
    var I = D.innsending, url = skjemaUrl();
    function linjer(k) { return h("ul", {}, t(k).split("|").map(function (x) { return h("li", {}, x); })); }
    function filtekst(k, id) {
      var f = I.felt.filter(function (x) { return x.id === id; })[0].filer;
      return t(k, { n: f.antall, mb: f.mb, t: f.typer.filter(function (x) { return x !== "jpeg"; }).join(", ").toUpperCase() });
    }
    function sporsmal1(type) {
      return h("div", {}, h("h3", {}, o(I.typer[type])), h("ul", {}, I.felt.filter(function (f) { return f.naar.indexOf(type) >= 0; }).map(function (f) {
        return h("li", {}, o(f.tekst), f.maa ? h("span", { class: "nivaa" }, " (" + t("b_maa") + ")") : null);
      })));
    }
    var savnes = D.maskiner.map(function (m) { return [m, Object.keys(m.belegg).filter(function (k) { return !gyldige(m.belegg[k]).length; })]; }).filter(function (x) { return x[1].length; })
      .sort(function (a, b) { return b[1].length - a[1].length || navn(a[0]).localeCompare(navn(b[0]), S.spraak, { numeric: true }); }).slice(0, 8);
    return side(h("h1", {}, t("b_t")), h("p", {}, t("b_i")),
      url ? [h("p", {}, h("a", { id: "skjema", class: "knapp hoved", href: url, target: "_blank", rel: "noopener noreferrer", "data-link-type": "external" }, t("b_knapp"))), h("p", { class: "nivaa" }, t("b_ny"))] : h("p", { class: "resultat", id: "skjema-stengt" }, t("b_stengt")),
      h("div", { class: "kolonner" },
        h("div", {}, h("h2", {}, t("b_bilder")), linjer("b_bilder_l"), h("p", {}, t("b_bilder_u"))),
        savnes.length ? h("div", {}, h("h2", {}, t("b_savnes")), h("p", {}, t("b_savnes_i")), h("ul", { id: "savnes" }, savnes.map(function (x) {
          return h("li", {}, inn("maskin-" + x[0].id, navn(x[0])), ": " + x[1].map(function (k) { return D.ui["b_f_" + k] ? t("b_f_" + k) : t("f_" + k).toLowerCase(); }).join(", "));
        }))) : null),
      h("h2", {}, t("b_lisens")), h("p", {}, t("b_lisens_1")), h("p", {}, t("b_lisens_2")),
      h("h2", {}, t("b_filer")), h("ul", {}, h("li", {}, filtekst("b_filer_b", "bilder")), h("li", {}, filtekst("b_filer_d", "dokument"))),
      url ? [h("h2", { id: "innsending-personvern" }, t("b_pv")), linjer("b_pv_l"), h("p", {}, o(I.leverandor))] : null, // vises når skjemaet er åpent
      h("details", { id: "sporsmal" }, h("summary", {}, t("b_spm")), h("div", { class: "inni" }, h("p", {}, t("b_spm_i")), h("div", { class: "kolonner" }, Object.keys(I.typer).map(sporsmal1)),
        h("h3", {}, t("b_godta")), h("ul", {}, I.samtykke.map(function (x) { return h("li", {}, o(x.tekst)); })))));
  }

  // ---------- til salgs ----------
  // Bare vanlige søkelenker. Ingen annonser hentes, lagres eller vises her.
  function salgsord(m) { return D.salg.sok[m.id] !== undefined ? D.salg.sok[m.id] : m.merke + " " + m.modell.split(/ [(«/]|, | og /)[0]; }
  function landene() {
    var f = D.salg.forst[S.spraak], l = {}; D.salg.land.forEach(function (x) { l[x.id] = x; });
    return f.map(function (i) { return l[i]; }).concat(D.salg.land.filter(function (x) { return f.indexOf(x.id) < 0; }));
  }
  function salgslenker(land, ord) {
    return h("dl", { class: "salg" }, land.map(function (x) {
      return h("div", {}, h("dt", {}, o(x.navn)), h("dd", {}, x.steder.map(function (y) {
        var q = (x.ord + " " + ord).trim(); if (y.mellomrom === "-") q = q.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "");
        return [h("a", { class: "knapp", href: y.url.replace("{q}", encodeURIComponent(q).replace(/%20/g, y.mellomrom)), target: "_blank", rel: "noopener noreferrer", "data-link-type": "external", "aria-label": y.navn + ", " + o(x.navn) + ". " + t("salg_ny") }, y.navn + " ↗"), " "];
      })));
    }));
  }
  function salgside(id) {
    var ms = D.maskiner.slice().sort(function (a, c) { return navn(a).localeCompare(navn(c), S.spraak, { numeric: true }); }), merke = merkene().filter(function (x) { return x.id !== "merke-flere-merker"; });
    var m = maskin[id], b = merke.filter(function (x) { return x.id === id; })[0], land = landene();
    return side(h("h1", {}, t("salg_t")), h("p", {}, t("salg_i")),
      h("label", { class: "felt salgsvalg", for: "salgsvalg" }, h("span", {}, t("salg_velg")), h("select", { id: "salgsvalg", onchange: function (e) { location.hash = "salg" + (e.target.value ? "-" + e.target.value : ""); } },
        h("option", { value: "", selected: !m && !b }, t("salg_alle")),
        h("optgroup", { label: t("merker") }, merke.map(function (x) { return h("option", { value: x.id, selected: x === b }, x.navn); })),
        h("optgroup", { label: t("salg_modeller") }, ms.map(function (x) { return h("option", { value: x.id, selected: x === m }, navn(x)); })))),
      m ? h("p", {}, t("salg_faa") + " ", m.id === "japansk-ha-1" ? inn("salg", t("salg_alle")) : inn("salg-" + merkeId(m), t("salg_merke", { m: merkeFor(m) })), ".") : null,
      salgslenker(land, m ? salgsord(m) : b ? b.navn : ""),
      h("div", { class: "resultat" }, h("h2", {}, t("salg_for")), h("ul", {}, t("salg_raad").split("|").map(function (x) { return h("li", {}, x); })), SIDER.trygg ? h("p", {}, inn("trygg", t("salg_trygg"))) : null),
      h("p", { class: "nivaa" }, t("salg_om")));
  }

  // ---------- ramme og ruter ----------
  var SIDER = { merker: merkeside, finn: finnside, trygg: tryggside, sok: sokeside, raad: raadside, deler: delerside, salg: salgside, ordliste: ordlisteside, kilder: kilderside, godkjent: godkjentside, avvist: avvistside, mangler: manglerside, bidra: bidraside, om: omside };
  if (UTKAST) delete SIDER.trygg; // siden handler mest om strøm
  if (!REDAKTOR) { delete SIDER.godkjent; delete SIDER.avvist; }
  // Disse sidene handler om kilder og finnes bare i avansert visning.
  var KILDESIDER = ["kilder", "godkjent", "avvist", "mangler"].filter(function (k) { return SIDER[k]; });
  function rute() { var r = location.hash.slice(1); return { bekreftelser: "kilder", sjekket: "godkjent" }[r] || r; }
  function erMerke(r) { return D.maskiner.some(function (m) { return merkeId(m) === r; }); }
  function erSalg(r) { return r.indexOf("salg-") === 0 && (Object.prototype.hasOwnProperty.call(maskin, r.slice(5)) || erMerke(r.slice(5))); }
  function ramme() {
    var r = rute(), topp = document.getElementById("topp"), bunn = document.getElementById("bunn");
    document.documentElement.lang = S.spraak; document.getElementById("hopp").textContent = t("hopp");
    topp.textContent = ""; bunn.textContent = "";
    legg(topp, [REDAKTOR || UTKAST ? h("div", { class: "varsel" }, h("div", { class: "bredde" }, t("varsel"), S.spraak === "no" ? null : " " + t("varsel_ov"))) : null,
      h("div", { class: "toppfelt" }, h("div", { class: "bredde" }, h("nav", { "aria-label": t("meny") }, inn("start", "UrticaOpenSewingMachines", { class: "navn" }),
        Object.keys(SIDER).filter(function (k) { return KILDESIDER.indexOf(k) < (S.teknisk ? 1 : 0); }).map(function (k) { return inn(k, t(k === "finn" || k === "trygg" || k === "sok" ? "m_" + k : k), r === k || k === "merker" && erMerke(r) || k === "salg" && erSalg(r) || k === "kilder" && (KILDESIDER.indexOf(r) >= 0 || /^kilde-\d+$/.test(r) && kildeNr[r.slice(6)]) ? { "aria-current": "page" } : {}); }),
        h("button", { type: "button", id: "visning", onclick: function () { S.teknisk = !S.teknisk; lagre(); tegn("visning"); } }, t(S.teknisk ? "til_enkel" : "til_avansert")),
        h("select", { id: "spraak", "aria-label": t("spraak_velg"), onchange: function (e) { S.spraak = e.target.value; lagre(); tegn("spraak"); } }, SPRAAK.map(function (k) { return h("option", { value: k, lang: k, selected: S.spraak === k }, SPRAAKNAVN[k]); })))))]);
    legg(bunn, [h("div", { class: "bredde" }, visningsvalg("bunnvis"), h("label", { class: "kryss", for: "husk" }, h("input", { type: "checkbox", id: "husk", checked: S.husk, onchange: function (e) {
      S.husk = e.target.checked; if (!lagre()) { S.husk = false; e.target.checked = false; si(t("husk_nei")); }
    } }), t(lager === "av" ? "husk" : "husk_valg")), h("p", {}, t("om_uavh")), h("p", {}, t("bygd", { v: D.versjon, d: D.bygd })))]);
  }
  function kildeSide(k) { return !REDAKTOR || k.id === sist || tydelig(k) === "unchecked" ? "kilder" : tydelig(k) === "approved" ? "godkjent" : "avvist"; }
  function nySide() {
    var k = /^kilde-\d+$/.test(rute()) ? kildeNr[rute().slice(6)] : null;
    sist = ""; if (k) { koFilter.type = ""; aapne[k.id] = true; }
  }
  function tegn(fokus) {
    var r = rute(), inh = document.getElementById("innhold"), m = r.indexOf("maskin-") === 0 && Object.prototype.hasOwnProperty.call(maskin, r.slice(7)) ? maskin[r.slice(7)] : null;
    var k1 = /^kilde-\d+$/.test(r) ? kildeNr[r.slice(6)] : null;
    var innhold = !r || r === "start" ? forside() : !S.teknisk && (k1 || KILDESIDER.indexOf(r) >= 0) ? side(h("p", {}, t("bare_avansert")), visningsvalg("vis")) : k1 ? SIDER[kildeSide(k1)]() : m ? maskinside(m) : erMerke(r) ? merkeside(r) : erSalg(r) ? salgside(r.slice(5)) : Object.prototype.hasOwnProperty.call(SIDER, r) ? SIDER[r]() : side(h("p", {}, t("finnes_ikke")));
    var y = window.scrollY; ramme(); inh.textContent = ""; legg(inh, [innhold]);
    document.title = (m ? navn(m) + " – " : erMerke(r) ? t("merker") + " – " : erSalg(r) ? t("salg_t") + " – " : D.ui[r] ? t(r) + " – " : "") + "UrticaOpenSewingMachines";
    if (typeof fokus === "string") { var f = document.getElementById(fokus); if (f) f.focus({ preventScroll: true }); window.scrollTo(0, y); }
  }
  function visKilde() {
    var p = /^kilde-\d+$/.test(rute()) ? document.getElementById(rute()) : null;
    if (p) { p.firstChild.focus(); p.scrollIntoView(); }
    return !!p;
  }
  function tilSok() { if (rute() === "sok") document.getElementById("q").focus(); else { tilSok.vent = true; location.hash = "sok"; } }
  window.addEventListener("hashchange", function () {
    if (rute() === "innhold") return;
    nySide(); tegn(); window.scrollTo(0, 0);
    if (visKilde()) return;
    if (tilSok.vent) { tilSok.vent = false; document.getElementById("q").focus(); } else document.getElementById("innhold").focus({ preventScroll: true });
  });
  document.getElementById("hopp").addEventListener("click", function (e) { e.preventDefault(); document.getElementById("innhold").focus(); });
  document.addEventListener("keydown", function (e) {
    var skriver = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName);
    if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "k") { e.preventDefault(); tilSok(); }
    else if (e.key === "/" && S.slash && !skriver && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); tilSok(); }
  });
  // Når siden får ny versjon mens den er åpen, tas visningen og det som er fylt ut, med videre.
  var hot = window.claude && window.claude.hot;
  if (hot && hot.snapshot) hot.snapshot(function () { return { spraak: S.spraak, teknisk: S.teknisk, navn: S.navn, utkast: utkast, aapne: aapne, finn: finnSvar, trygg: trygg, sok: sok }; });
  function start(d) {
    if (d && d.utkast) { S.spraak = d.spraak; S.teknisk = d.teknisk; S.navn = d.navn; utkast = d.utkast; aapne = d.aapne; finnSvar = d.finn; trygg = d.trygg; sok = d.sok; }
    nySide(); tegn(); visKilde();
  }
  if (hot && hot.ready) hot.ready(start); else start(null);
  startLager();
})();
