/* Henk Basis — het enige script. Elk blok werkt los; zonder script werkt de app ook (gewone links en formulieren). */

/* Kopmenu (K7): aanwijzen (laptop) of tikken (telefoon) klapt open; Esc of buiten klikken sluit.
   Zonder script is de knop een gewone link. (Overgenomen uit Heerd, stap 57.) */
(function () {
  "use strict";
  var menus = Array.prototype.slice.call(document.querySelectorAll("[data-kopmenu]"));
  if (!menus.length) return;
  function sluit(behalve) {
    menus.forEach(function (m) {
      if (m === behalve) return;
      m.classList.remove("is-open");
      m.querySelector(".kopmenu__knop").setAttribute("aria-expanded", "false");
    });
  }
  menus.forEach(function (m) {
    var knop = m.querySelector(".kopmenu__knop");
    // Het is een link (werkt zonder script), maar gedraagt zich als knop: zo noemt een schermlezer hem ook,
    // en dan hoort ook de spatiebalk te werken.
    knop.setAttribute("role", "button");
    knop.addEventListener("keydown", function (e) {
      if (e.key === " ") { e.preventDefault(); knop.click(); }
    });
    // Tab je het menu uit, dan gaat het dicht (anders bedekt het de pagina).
    m.addEventListener("focusout", function (e) {
      if (e.relatedTarget && !m.contains(e.relatedTarget)) sluit(null);
    });
    knop.addEventListener("click", function (e) {
      if (e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault();
      var open = !m.classList.contains("is-open");
      sluit(m);
      m.classList.toggle("is-open", open);
      knop.setAttribute("aria-expanded", open ? "true" : "false");
    });
    m.addEventListener("mouseenter", function () { knop.setAttribute("aria-expanded", "true"); });
    m.addEventListener("mouseleave", function () { if (!m.classList.contains("is-open")) knop.setAttribute("aria-expanded", "false"); });
  });
  document.addEventListener("click", function (e) { if (!e.target.closest("[data-kopmenu]")) sluit(null); });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    var open = menus.filter(function (m) { return m.classList.contains("is-open"); })[0];
    sluit(null);
    if (open) open.querySelector(".kopmenu__knop").focus();
  });
})();

/* Weergave (K3–K6): tekstgrootte en licht/donker meteen toepassen, en op de achtergrond bewaren.
   Zonder script post het formulier gewoon en laadt de pagina opnieuw. */
(function () {
  "use strict";
  var form = document.querySelector("[data-weergave]");
  if (!form) return;
  var html = document.documentElement;
  function pas(naam, waarde) {
    if (naam === "thema") {
      if (waarde === "auto") html.removeAttribute("data-thema"); else html.setAttribute("data-thema", waarde);
      var meta = document.querySelector('meta[name="color-scheme"]');
      if (meta) meta.content = { licht: "light", donker: "dark" }[waarde] || "light dark";
    } else if (naam === "tekstgrootte") {
      if (waarde === "normaal") html.removeAttribute("data-tekst"); else html.setAttribute("data-tekst", waarde);
    }
    form.querySelectorAll('button[name="' + naam + '"]').forEach(function (b) {
      b.setAttribute("aria-pressed", b.value === waarde ? "true" : "false");
    });
  }
  form.addEventListener("click", function (e) {
    var knop = e.target.closest("button[name]");
    if (!knop || !window.fetch) return;
    e.preventDefault();
    pas(knop.name, knop.value);
    var data = new FormData(form);
    data.set(knop.name, knop.value);
    fetch(form.action, { method: "POST", body: data, headers: { "X-Snel": "1" }, credentials: "same-origin" })
      .catch(function () { form.requestSubmit ? form.requestSubmit(knop) : form.submit(); });
  });
})();

/* Toasts (P3): verdwijnen na een paar seconden. data-toon-toast="tekst" laat er een zien (stijlgids). */
(function () {
  "use strict";
  function verdwijn(t) {
    // 6 seconden: lang genoeg om rustig te lezen. Met de muis erop of met focus blijft hij staan.
    var weg = function () { t.classList.add("is-weg"); setTimeout(function () { t.remove(); }, 400); };
    var klok = setTimeout(weg, 6000);
    t.addEventListener("mouseenter", function () { clearTimeout(klok); });
    t.addEventListener("mouseleave", function () { klok = setTimeout(weg, 3000); });
  }
  document.querySelectorAll(".toast").forEach(verdwijn);
  document.addEventListener("click", function (e) {
    var knop = e.target.closest("[data-toon-toast]");
    if (!knop) return;
    var bak = document.querySelector(".toasts");
    if (!bak) { bak = document.createElement("div"); bak.className = "toasts"; bak.setAttribute("role", "status"); document.body.appendChild(bak); }
    var t = document.createElement("p");
    t.className = "toast";
    t.textContent = knop.getAttribute("data-toon-toast");
    bak.appendChild(t);
    verdwijn(t);
  });
})();

/* Terug (besluit uit Heerd, stap 57): "terug" gaat altijd naar de vorige pagina die je echt bekeek, op dezelfde plek.
   Per tabblad houden we een spoor bij van bekeken pagina's. Formulieren (nieuw, bewerken, inloggen …) tellen
   niet mee: na opslaan wijst terug naar waar je vóór het formulier was. De scrollpositie wordt per pagina
   onthouden en hersteld als je terugkomt (met de terug-link of de terugknop van de browser).
   Blijf op je plek (0.12.2): kies je op dezelfde pagina iets anders (periode, filter, sortering, segment, bladeren,
   een schakelaar), dan komt de pagina terug op dezelfde hoogte. Een link naar een andere pagina, een link met #anker
   en de menu's in de kop en onderbalk beginnen gewoon bovenaan. Een link binnen [data-blijf] (bv. bladeren naar de
   vorige periode, ander adres) houdt de hoogte ook vast.
   Pas FORMULIER aan als een app andere woorden voor formulierpagina's gebruikt. */
(function () {
  "use strict";
  var opslag;
  try { opslag = window.sessionStorage; opslag.setItem("app-test", "1"); } catch (e) { opslag = null; }
  function sleutel(adres) {
    var u = new URL(adres, location.href);
    u.searchParams.delete("bewerk");
    return u.pathname + u.search;
  }
  var hier = sleutel(location.href);
  var FORMULIER = /\/(bewerken|nieuw|toevoegen|weg|inloggen|uitloggen|wachtwoord|welkom|weergave)(\/|\?|$)/;
  function isFormulier(k) { return FORMULIER.test(k); }
  function korteTitel() {
    var h1 = document.querySelector("main h1");
    if (location.pathname === "/") return "Start";
    var t = (h1 && h1.textContent.trim()) || document.title.split(" · ")[0];
    return t.length > 60 ? t.slice(0, 58).replace(/\s+\S*$/, "") + "…" : t;
  }
  function lees(k, std) { try { var v = opslag.getItem(k); return v === null ? std : v; } catch (e) { return std; } }
  function schrijf(k, v) { try { opslag.setItem(k, v); } catch (e) {} }
  function zetLabel(a, titel) {
    if (!titel) return;
    var icoon = a.querySelector("svg");
    a.textContent = " " + titel;
    if (icoon) a.insertBefore(icoon, a.firstChild);
  }
  if (!opslag) return;

  if (!isFormulier(hier)) schrijf("app-titel:" + hier, korteTitel());
  var spoor = [];
  try { spoor = JSON.parse(lees("app-spoor", "[]")) || []; } catch (e) { spoor = []; }
  var top = spoor[spoor.length - 1];
  if (top === hier) {
    // opnieuw geladen, of opgeslagen en terug op dezelfde pagina: niets
  } else if (spoor.length > 1 && spoor[spoor.length - 2] === hier) {
    spoor.pop();                                   // een stap terug (link of terugknop)
  } else {
    while (spoor.length && isFormulier(spoor[spoor.length - 1]) && !isFormulier(hier)) spoor.pop();
    if (spoor[spoor.length - 1] !== hier) spoor.push(hier);
  }
  if (spoor.length > 60) spoor = spoor.slice(-60);
  schrijf("app-spoor", JSON.stringify(spoor));

  var vorige = spoor.length > 1 ? spoor[spoor.length - 2] : null;
  if (vorige) {
    document.querySelectorAll("a.terug").forEach(function (a) {
      a.href = vorige;
      zetLabel(a, lees("app-titel:" + vorige, null));
      a.addEventListener("click", function () { schrijf("app-herstel", vorige); });
    });
  }

  // scrollpositie: onthouden tijdens het lezen, herstellen bij terugkomen
  var nav = performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
  var herstel = lees("app-herstel", null) === hier;
  if (herstel) { try { opslag.removeItem("app-herstel"); } catch (e) {} }
  var blijf = null;
  try { blijf = JSON.parse(lees("app-blijf", "null")); } catch (e) { blijf = null; }
  if (blijf) { try { opslag.removeItem("app-blijf"); } catch (e) {} }
  var blijfY = blijf && blijf.pad === location.pathname && Date.now() - blijf.t < 30000 && !location.hash ? blijf.y : 0;
  if (blijfY > 0 || ((herstel || (nav && nav.type === "back_forward")) && !location.hash)) {
    var y = blijfY > 0 ? blijfY : parseInt(lees("app-scroll:" + hier, ""), 10);
    if (y > 0) {
      if ("scrollRestoration" in history) history.scrollRestoration = "manual";
      var zet = function () { if (Math.abs(window.scrollY - y) > 40) window.scrollTo(0, y); };
      zet();
      window.addEventListener("load", zet);
      setTimeout(zet, 300);
    }
  }
  var wacht = null;
  var bewaar = function () { schrijf("app-scroll:" + hier, String(Math.round(window.scrollY))); };
  window.addEventListener("scroll", function () { clearTimeout(wacht); wacht = setTimeout(bewaar, 250); }, { passive: true });
  window.addEventListener("pagehide", bewaar);

  // Blijf op je plek: vlak voor het verlaten van de pagina de hoogte meegeven als het naar dezelfde pagina gaat.
  function onthoudPlek(pad) {
    schrijf("app-blijf", JSON.stringify({ pad: pad, y: Math.round(window.scrollY), t: Date.now() }));
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (a.target && a.target !== "_self") return;
    if (a.closest(".kop, .onderbalk") || a.hasAttribute("download")) return;
    var u = new URL(a.href, location.href);
    if (u.origin !== location.origin || u.hash) return;
    if (u.pathname !== location.pathname && !a.closest("[data-blijf]")) return;
    onthoudPlek(u.pathname);
  });
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (!f || f.closest(".kop, .onderbalk") || (f.target && f.target !== "_self")) return;
    onthoudPlek(location.pathname);   // gaat het formulier naar een andere pagina, dan past het pad niet en gebeurt er niets
  });
})();

/* Kopieerknop: data-kopieer="#id-van-het-veld". Lukt het klembord niet, dan wordt de tekst geselecteerd. */
(function () {
  "use strict";
  document.addEventListener("click", function (e) {
    var knop = e.target.closest("[data-kopieer]");
    if (!knop) return;
    var veld = document.querySelector(knop.getAttribute("data-kopieer"));
    if (!veld) return;
    var label = knop.innerHTML;
    function klaar() { knop.textContent = "Gekopieerd"; setTimeout(function () { knop.innerHTML = label; }, 1800); }
    function selecteer() { veld.focus(); veld.select(); }
    try { navigator.clipboard.writeText(veld.value).then(klaar, selecteer); } catch (x) { selecteer(); }
  });
})();

/* Nieuw account: inlognaam voorstellen zodra de naam is ingevuld (alleen als het veld nog leeg is of een voorstel bevat). */
(function () {
  "use strict";
  var naam = document.querySelector("[data-voorstel]");
  var veld = document.getElementById("v-inlognaam");
  if (!naam || !veld || !window.fetch) return;
  var vorig = veld.value;
  naam.addEventListener("change", function () {
    if (veld.value && veld.value !== vorig) return;     // zelf aangepast: niet overschrijven
    fetch(naam.getAttribute("data-voorstel") + "?naam=" + encodeURIComponent(naam.value), { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { if (d && d.inlognaam) { veld.value = d.inlognaam; vorig = d.inlognaam; } })
      .catch(function () {});
  });
})();

/* Offline (vinkje W1): service worker aanmelden, balk tonen zonder netwerk, cache wissen bij uitloggen. */
(function () {
  "use strict";
  var sw = document.body.getAttribute("data-offline");
  var balk = document.querySelector("[data-offlinebalk]");
  if (!sw || !("serviceWorker" in navigator)) return;
  navigator.serviceWorker.register(sw, { scope: "/" }).catch(function () {});
  function toon() {
    if (!balk) return;
    balk.hidden = navigator.onLine;
    var t = balk.querySelector("[data-offline-tijd]");
    if (t) t.textContent = document.body.getAttribute("data-gemaakt") || "eerder";
  }
  window.addEventListener("online", toon);
  window.addEventListener("offline", toon);
  toon();
  document.querySelectorAll('form[action$="/uitloggen"]').forEach(function (f) {
    f.addEventListener("submit", function () {
      if (navigator.serviceWorker.controller) navigator.serviceWorker.controller.postMessage("wis");
    });
  });
})();

/* Filters (0.3.0; 0.14.0 altijd ingeklapt, gewoon een <details>, geen script nodig).
   Een keuzelijst in een form[data-auto-verstuur] verstuurt meteen bij een andere keuze. Zonder script: met knop.
   Ook een schakelaar in zo'n formulier (0.12.1, macro schakelaar_direct): omzetten = meteen opslaan. */
(function () {
  "use strict";
  document.addEventListener("change", function (e) {
    var form = e.target.closest("form[data-auto-verstuur]");
    if (form && (e.target.tagName === "SELECT" || e.target.closest(".schakelaar"))) form.requestSubmit ? form.requestSubmit() : form.submit();
  });
  // 0.37.0: een leeg veld met data-weg-als-leeg (veld Periode: van, tot, Ga naar) gaat niet mee in de url
  document.addEventListener("formdata", function (e) {
    Array.prototype.forEach.call(e.target.elements || [], function (v) {
      if (!v.name || v.value || !v.hasAttribute("data-weg-als-leeg")) return;
      var rest = e.formData.getAll(v.name).filter(function (x) { return x !== ""; });
      e.formData.delete(v.name);
      rest.forEach(function (x) { e.formData.append(v.name, x); });
    });
  }, true);
})();

/* Kiezer (0.3.0, V3): meer dan één waarde kiezen met zoeken en chips. De vinkjes uit de macro blijven de bron van
   waarheid (ze gaan met het formulier mee); het script verbergt ze en zet er een zoekveld met chips en een lijst voor.
   Toetsen: ↓/↑ door de lijst, Enter kiest (of haalt weg), Backspace in een leeg veld haalt de laatste chip weg,
   Esc sluit de lijst. Een chip aanklikken (of Enter/spatie erop) haalt hem weg.
   0.27.0: de lijst blijft open tot Esc, "Klaar" of een tik ernaast; gekozen opties houden hun plek en een vinkje.
   0.4.0: data-zoekbron = suggesties bij het typen ophalen (?q=…, plus de velden uit data-zoek-met), voor lange lijsten. */
(function () {
  "use strict";
  var MAX = 60, teller = 0;
  function maak(tag, klasse, tekst) {
    var el = document.createElement(tag);
    if (klasse) el.className = klasse;
    if (tekst != null) el.textContent = tekst;
    return el;
  }
  function kruis() {
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "icoon"); svg.setAttribute("aria-hidden", "true"); svg.setAttribute("focusable", "false");
    var use = document.createElementNS(ns, "use");
    use.setAttribute("href", "#i-kruis");
    svg.appendChild(use);
    return svg;
  }

  function kiezer(veld) {
    var nr = ++teller;
    var vinkjes = veld.querySelector(".kiezer__vinkjes");
    var legend = veld.querySelector("legend");
    var naam = (veld.querySelector("input[type=checkbox]") || veld.querySelector(".kiezer__invoer") || {}).name;
    if (!vinkjes || !naam) return;
    var vrij = veld.hasAttribute("data-vrij");
    var bron = veld.getAttribute("data-bron");
    var zoekbron = veld.getAttribute("data-zoekbron");
    var zoekMet = (veld.getAttribute("data-zoek-met") || "").split(/\s+/).filter(Boolean);
    var label = legend ? legend.textContent.trim() : naam;

    // opties: { waarde, tekst, klasse } uit de vinkjes; met bron komen er later meer bij
    var opties = [], bekend = {};
    function voegOptie(waarde, tekst, klasse, meta) {
      if (bekend[waarde]) return bekend[waarde];
      bekend[waarde] = { waarde: waarde, tekst: tekst || waarde, klasse: klasse || "", meta: meta || "" };
      opties.push(bekend[waarde]);
      return bekend[waarde];
    }
    function rij(r) {                                  // [waarde, tekst] of { waarde, tekst, meta } of "waarde"
      if (Array.isArray(r)) return voegOptie(String(r[0]), String(r[1] == null ? r[0] : r[1]));
      if (r && typeof r === "object") return voegOptie(String(r.waarde), String(r.tekst || r.waarde), "", r.meta ? String(r.meta) : "");
      return voegOptie(String(r), String(r));
    }
    function vinkje(waarde) {
      return Array.prototype.filter.call(vinkjes.querySelectorAll("input[type=checkbox]"), function (i) { return i.value === waarde; })[0];
    }
    Array.prototype.forEach.call(vinkjes.querySelectorAll(".kiezer__vinkje"), function (l) {
      var i = l.querySelector("input");
      var klasse = l.className.replace("kiezer__vinkje", "").trim();
      voegOptie(i.value, l.textContent.trim(), klasse);
    });

    // opbouw: vak (chips + zoekveld), lijst, statusregel
    var invoer = veld.querySelector(".kiezer__invoer");
    if (invoer) invoer.removeAttribute("name");          // het zoekveld zelf gaat niet mee met het formulier
    else invoer = maak("input", "kiezer__invoer");
    invoer.classList.remove("invoer");
    invoer.type = "text";
    invoer.id = invoer.id || "kiezer-" + nr;
    invoer.setAttribute("role", "combobox");
    invoer.setAttribute("aria-autocomplete", "list");
    invoer.setAttribute("aria-expanded", "false");
    invoer.setAttribute("aria-label", label + ": zoek of kies");
    invoer.autocomplete = "off";
    var vak = maak("div", "kiezer__vak");
    var chips = maak("span", "kiezer__chips");
    vak.appendChild(chips);
    vak.appendChild(invoer);
    var lijst = maak("ul", "kiezer__lijst");
    lijst.id = "kiezer-lijst-" + nr;
    lijst.setAttribute("role", "listbox");
    lijst.setAttribute("aria-multiselectable", "true");
    lijst.setAttribute("aria-label", label);
    // 0.27.0: lijst en "Klaar" samen in een uitklapvak; de lijst blijft open tot Esc, Klaar of een tik ernaast
    var uitklap = maak("div", "kiezer__uitklap");
    uitklap.hidden = true;
    uitklap.appendChild(lijst);
    var klaar = maak("button", "knop knop--stil kiezer__klaar", "Klaar");
    klaar.type = "button";
    uitklap.appendChild(klaar);
    invoer.setAttribute("aria-controls", lijst.id);
    var status = maak("p", "onzichtbaar");
    status.setAttribute("role", "status");
    vinkjes.hidden = true;
    vinkjes.parentNode.insertBefore(vak, vinkjes.nextSibling);
    vak.parentNode.insertBefore(uitklap, vak.nextSibling);
    veld.appendChild(status);
    veld.classList.add("is-actief");

    function gekozen() {
      return Array.prototype.filter.call(vinkjes.querySelectorAll("input[type=checkbox]"), function (i) { return i.checked; })
        .map(function (i) { return i.value; });
    }
    function zeg(t) { status.textContent = ""; setTimeout(function () { status.textContent = t; }, 50); }

    var plaatshouder = veld.getAttribute("data-plaatshouder") || "";
    function tekenChips() {
      chips.textContent = "";
      invoer.placeholder = gekozen().length ? "" : plaatshouder;
      gekozen().forEach(function (w) {
        var o = bekend[w] || { tekst: w, klasse: "" };
        var knop = maak("button", "kiezer__chip" + (o.klasse ? " " + o.klasse : ""));
        knop.type = "button";
        knop.setAttribute("data-waarde", w);
        knop.setAttribute("aria-label", o.tekst + " weghalen");
        if (o.klasse) { var stip = maak("span", "kiezer__stip"); stip.setAttribute("aria-hidden", "true"); knop.appendChild(stip); }
        knop.appendChild(maak("span", null, o.meta ? o.tekst + " · " + o.meta : o.tekst));
        knop.appendChild(kruis());
        chips.appendChild(knop);
      });
    }

    function zet(waarde, aan) {
      var i = vinkje(waarde);
      if (!i && aan) {
        var l = maak("label", "kiezer__vinkje");
        i = maak("input");
        i.type = "checkbox"; i.name = naam; i.value = waarde;
        l.appendChild(i); l.appendChild(maak("span", null, waarde));
        vinkjes.appendChild(l);
        if (!bekend[waarde]) voegOptie(waarde, waarde, "");
      }
      if (!i) return;
      i.checked = aan;
      tekenChips();
      var tekst = (bekend[waarde] || { tekst: waarde }).tekst;
      zeg(tekst + (aan ? " gekozen" : " weggehaald") + ". " + gekozen().length + " gekozen.");
      veld.dispatchEvent(new Event("change", { bubbles: true }));
    }

    var actief = -1, zichtbaar = [];
    function open() { return !uitklap.hidden; }
    function sluit() { uitklap.hidden = true; invoer.setAttribute("aria-expanded", "false"); invoer.removeAttribute("aria-activedescendant"); actief = -1; }
    function markeer(n) {
      var items = lijst.querySelectorAll("[role=option]");
      if (!items.length) { actief = -1; return; }
      actief = (n + items.length) % items.length;
      Array.prototype.forEach.call(items, function (el, k) { el.classList.toggle("is-actief", k === actief); });
      invoer.setAttribute("aria-activedescendant", items[actief].id);
      items[actief].scrollIntoView({ block: "nearest" });
    }
    function toon() {
      var q = invoer.value.trim().toLowerCase();
      var keuze = gekozen();
      var begin = [], midden = [];
      if (zoekbron) {                                 // de server zoekt en sorteert; zonder tekst: wat gekozen is
        if (q) begin = gevonden || [];
        else begin = opties.filter(function (o) { return keuze.indexOf(o.waarde) >= 0; });
      } else opties.forEach(function (o) {
        var t = o.tekst.toLowerCase();
        if (!q) begin.push(o);
        else if (t.indexOf(q) === 0) begin.push(o);
        else if (t.indexOf(q) > 0) midden.push(o);
      });
      zichtbaar = begin.concat(midden).slice(0, MAX);
      lijst.textContent = "";
      var exact = q && opties.some(function (o) { return o.tekst.toLowerCase() === q || o.waarde.toLowerCase() === q; });
      zichtbaar.forEach(function (o, k) {
        var li = maak("li", "kiezer__optie" + (o.klasse ? " " + o.klasse : ""));
        li.setAttribute("role", "option");
        li.id = lijst.id + "-" + k;
        li.setAttribute("data-waarde", o.waarde);
        li.setAttribute("aria-selected", keuze.indexOf(o.waarde) >= 0 ? "true" : "false");
        if (o.klasse) { var stip = maak("span", "kiezer__stip"); stip.setAttribute("aria-hidden", "true"); li.appendChild(stip); }
        li.appendChild(maak("span", null, o.tekst));
        if (o.meta) li.appendChild(maak("span", "kiezer__meta", o.meta));
        lijst.appendChild(li);
      });
      if (vrij && q && !exact) {
        var nieuw = maak("li", "kiezer__optie", "“" + invoer.value.trim() + "” toevoegen");
        nieuw.setAttribute("role", "option"); nieuw.id = lijst.id + "-nieuw";
        nieuw.setAttribute("aria-selected", "false");
        nieuw.setAttribute("data-waarde", invoer.value.trim());
        lijst.appendChild(nieuw);
      }
      if (!lijst.children.length) {
        var leeg = maak("li", "kiezer__optie kiezer__optie--leeg", q ? (zoekbron && (bezig || gevonden === null) ? "Zoeken…" : "Niets gevonden") : "Typ om te zoeken");
        leeg.setAttribute("aria-hidden", "true");
        lijst.appendChild(leeg);
      }
      uitklap.hidden = false;
      invoer.setAttribute("aria-expanded", "true");
      actief = -1;
      invoer.removeAttribute("aria-activedescendant");
      lijst.scrollTop = 0;
      if (q) markeer(0);
    }
    function kies(li) {
      var w = li.getAttribute("data-waarde");
      if (w == null) return;
      var aan = li.getAttribute("aria-selected") !== "true";
      zet(w, aan);
      invoer.value = "";
      toon();
    }

    var geladen = !bron;
    function laadBron() {
      if (geladen || !window.fetch) return;
      geladen = true;
      fetch(bron, { credentials: "same-origin" })
        .then(function (r) { return r.ok ? r.json() : []; })
        .then(function (rijen) {
          (rijen || []).forEach(rij);
          if (open()) toon();
        })
        .catch(function () {});
    }

    // zoekbron: na een korte pauze in het typen ophalen; een oud antwoord dat later binnenkomt telt niet meer
    var gevonden = null, bezig = false, wacht = null, vraagNr = 0;
    function zoek() {
      clearTimeout(wacht);
      var q = invoer.value.trim();
      if (!q) { gevonden = null; bezig = false; return; }
      bezig = true;
      wacht = setTimeout(function () {
        if (!window.fetch) return;
        var nr = ++vraagNr;
        var delen = ["q=" + encodeURIComponent(q)];
        var form = veld.closest("form");
        if (form && zoekMet.length) {
          var data = new FormData(form);
          zoekMet.forEach(function (n) {
            data.getAll(n).forEach(function (w) { if (w !== "") delen.push(encodeURIComponent(n) + "=" + encodeURIComponent(w)); });
          });
        }
        fetch(zoekbron + (zoekbron.indexOf("?") >= 0 ? "&" : "?") + delen.join("&"), { credentials: "same-origin" })
          .then(function (r) { return r.ok ? r.json() : []; })
          .then(function (rijen) {
            if (nr !== vraagNr) return;
            bezig = false;
            gevonden = (rijen || []).map(rij);
            if (open() || document.activeElement === invoer) toon();
          })
          .catch(function () { if (nr === vraagNr) { bezig = false; gevonden = []; toon(); } });
      }, 200);
    }

    vak.addEventListener("click", function (e) {
      var chip = e.target.closest(".kiezer__chip");
      if (chip) { zet(chip.getAttribute("data-waarde"), false); invoer.focus(); return; }
      invoer.focus();
    });
    invoer.addEventListener("focus", laadBron);
    invoer.addEventListener("click", function () { if (!open()) toon(); });
    invoer.addEventListener("input", function () { if (zoekbron) zoek(); toon(); });
    invoer.addEventListener("keydown", function (e) {
      var items = lijst.querySelectorAll("[role=option]");
      if (e.key === "ArrowDown") { e.preventDefault(); if (!open()) toon(); markeer(actief + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); if (!open()) toon(); markeer(actief - 1); }
      else if (e.key === "Enter") {
        if (open() && actief >= 0 && items[actief]) { e.preventDefault(); kies(items[actief]); }
        else if (invoer.value.trim()) {
          e.preventDefault();                         // Enter in het zoekveld verstuurt het formulier niet
          var q = invoer.value.trim().toLowerCase();
          var treffer = (zoekbron ? (gevonden || []) : opties).filter(function (o) { return o.tekst.toLowerCase() === q || o.waarde.toLowerCase() === q; })[0];
          if (treffer) zet(treffer.waarde, true); else if (vrij) zet(invoer.value.trim(), true);
          invoer.value = ""; toon();
        }
      }
      else if (e.key === "Escape") {
        if (open()) { e.preventDefault(); e.stopPropagation(); sluit(); }
        else if (invoer.value) { e.preventDefault(); invoer.value = ""; }
      }
      else if (e.key === "Backspace" && !invoer.value) {
        var keuze = gekozen();
        if (keuze.length) zet(keuze[keuze.length - 1], false);
      }
    });
    uitklap.addEventListener("mousedown", function (e) { e.preventDefault(); });   // focus blijft in het zoekveld
    lijst.addEventListener("click", function (e) {
      var li = e.target.closest("[role=option]");
      if (li) { kies(li); invoer.focus(); }
    });
    veld.addEventListener("focusout", function (e) { if (!e.relatedTarget || !veld.contains(e.relatedTarget)) sluit(); });
    klaar.addEventListener("click", function () { sluit(); invoer.focus(); });
    klaar.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); sluit(); invoer.focus(); }
    });
    // 0.27.0: een gekozen optie wordt na het kiezen opnieuw getekend en hangt dan niet meer in de pagina; zo'n klik
    // telt niet als "ernaast" (anders klapte de lijst na elke keuze met de muis of een tik dicht)
    document.addEventListener("click", function (e) { if (e.target.isConnected && !veld.contains(e.target)) sluit(); });
    tekenChips();
  }

  Array.prototype.forEach.call(document.querySelectorAll("[data-kiezer]"), kiezer);
})();

/* Zoekbalk (0.4.0): zoeken met suggesties in de kop. Breed staat het veld in de kop; smal opent de loepknop het veld
   onder de kop. Suggesties komen bij het typen uit data-bron (?q=…) als [{tekst, url, meta, soort}]; een nieuwe
   'soort' krijgt een kopje. Toetsen: ↓/↑ door de suggesties, Enter opent de gekozen (zonder keuze: gewoon zoeken),
   Esc sluit de lijst en daarna het veld. Zonder script: GET-formulier (breed) of link naar de zoekpagina (smal). */
(function () {
  "use strict";
  var teller = 0;
  function maak(tag, klasse, tekst) {
    var el = document.createElement(tag);
    if (klasse) el.className = klasse;
    if (tekst != null) el.textContent = tekst;
    return el;
  }

  function zoekbalk(balk) {
    var nr = ++teller;
    var openKnop = balk.querySelector(".zoekbalk__open");
    var form = balk.querySelector(".zoekbalk__formulier");
    var invoer = balk.querySelector(".zoekbalk__invoer");
    var sluitKnop = balk.querySelector(".zoekbalk__sluit");
    var bron = balk.getAttribute("data-bron");
    if (!form || !invoer) return;

    // Smal: de loepknop opent het veld in plaats van naar de zoekpagina te gaan.
    function klap(aan) {
      balk.classList.toggle("is-open", aan);
      openKnop.setAttribute("aria-expanded", aan ? "true" : "false");
      if (aan) { invoer.focus(); invoer.select(); }      // oude tekst geselecteerd: typen vervangt hem
      else { sluitLijst(); openKnop.focus(); }
    }
    openKnop.setAttribute("role", "button");
    openKnop.setAttribute("aria-expanded", "false");
    openKnop.setAttribute("aria-controls", form.id = "zoekbalk-" + nr);
    openKnop.addEventListener("click", function (e) { e.preventDefault(); klap(!balk.classList.contains("is-open")); });
    openKnop.addEventListener("keydown", function (e) { if (e.key === " ") { e.preventDefault(); klap(true); } });
    if (sluitKnop) { sluitKnop.hidden = false; sluitKnop.addEventListener("click", function () { klap(false); }); }

    if (!bron || !window.fetch) return;
    var lijst = maak("ul", "zoekbalk__lijst");
    lijst.id = "zoekbalk-lijst-" + nr;
    lijst.setAttribute("role", "listbox");
    lijst.setAttribute("aria-label", "Suggesties");
    lijst.hidden = true;
    form.appendChild(lijst);
    var status = maak("p", "onzichtbaar");
    status.setAttribute("role", "status");
    form.appendChild(status);
    invoer.setAttribute("role", "combobox");
    invoer.setAttribute("aria-autocomplete", "list");
    invoer.setAttribute("aria-expanded", "false");
    invoer.setAttribute("aria-controls", lijst.id);

    var actief = -1, wacht = null, vraagNr = 0;
    function opties() { return lijst.querySelectorAll("[role=option]"); }
    function sluitLijst() { lijst.hidden = true; invoer.setAttribute("aria-expanded", "false"); invoer.removeAttribute("aria-activedescendant"); actief = -1; }
    function markeer(n) {
      var items = opties();
      if (!items.length) return;
      actief = (n + items.length) % items.length;
      Array.prototype.forEach.call(items, function (el, k) { el.classList.toggle("is-actief", k === actief); });
      invoer.setAttribute("aria-activedescendant", items[actief].id);
      items[actief].scrollIntoView({ block: "nearest" });
    }
    function teken(rijen, q) {
      lijst.textContent = "";
      actief = -1;
      invoer.removeAttribute("aria-activedescendant");
      var soort = null;
      rijen.forEach(function (r, k) {
        if (r.soort && r.soort !== soort) {
          soort = r.soort;
          var kop = maak("li", "zoekbalk__groep", soort);
          kop.setAttribute("role", "presentation");
          lijst.appendChild(kop);
        }
        var li = maak("li", "zoekbalk__optie");
        li.setAttribute("role", "option");
        li.id = lijst.id + "-" + k;
        li.setAttribute("data-url", r.url);
        li.appendChild(maak("span", "zoekbalk__tekst", r.tekst));
        if (r.meta) li.appendChild(maak("span", "zoekbalk__meta", r.meta));
        lijst.appendChild(li);
      });
      if (!rijen.length) {
        var leeg = maak("li", "zoekbalk__optie zoekbalk__optie--leeg", "Geen suggesties. Enter zoekt op “" + q + "”.");
        leeg.setAttribute("aria-hidden", "true");
        lijst.appendChild(leeg);
      }
      lijst.hidden = false;
      invoer.setAttribute("aria-expanded", "true");
      status.textContent = rijen.length ? rijen.length + " suggesties" : "Geen suggesties";
    }
    function zoek() {
      clearTimeout(wacht);
      var q = invoer.value.trim();
      if (!q) { vraagNr++; sluitLijst(); return; }
      wacht = setTimeout(function () {
        var nr = ++vraagNr;
        fetch(bron + (bron.indexOf("?") >= 0 ? "&" : "?") + "q=" + encodeURIComponent(q), { credentials: "same-origin" })
          .then(function (r) { return r.ok ? r.json() : []; })
          .then(function (rijen) { if (nr === vraagNr && document.activeElement === invoer) teken(rijen || [], q); })
          .catch(function () {});
      }, 200);
    }
    function ga(li) { if (li && li.getAttribute("data-url")) window.location.href = li.getAttribute("data-url"); }

    invoer.addEventListener("input", zoek);
    invoer.addEventListener("keydown", function (e) {
      var open = !lijst.hidden;
      if (e.key === "ArrowDown") { e.preventDefault(); if (open) markeer(actief + 1); else zoek(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); if (open) markeer(actief - 1); }
      else if (e.key === "Enter" && open && actief >= 0) { e.preventDefault(); ga(opties()[actief]); }
      else if (e.key === "Escape") {
        e.preventDefault();
        if (open) sluitLijst();
        else if (balk.classList.contains("is-open")) klap(false);
        else invoer.value = "";
      }
    });
    lijst.addEventListener("mousedown", function (e) { e.preventDefault(); });   // focus blijft in het zoekveld
    lijst.addEventListener("click", function (e) { ga(e.target.closest("[role=option]")); });
    balk.addEventListener("focusout", function (e) {
      if (e.relatedTarget && balk.contains(e.relatedTarget)) return;
      sluitLijst();
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll("[data-zoekbalk]"), zoekbalk);
})();

/* Sorteerkeuze (0.5.0): Esc klapt "Sorteren" weer dicht, de focus gaat terug naar de knop. Openen en kiezen
   werken zonder script (details + links). */
document.addEventListener("keydown", function (e) {
  if (e.key !== "Escape") return;
  var open = e.target.closest && e.target.closest("details[data-sorteerkeuze][open], details[data-periodekeuze][open]");
  if (!open) return;
  open.open = false;
  open.querySelector("summary").focus();
});

/* Hoe werkt dit? (0.18.0): de ? naast de titel klapt de uitleg eronder open en dicht. Zonder script is het een
   link naar #uitleg (opent via :target). Esc in de uitleg of op de knop sluit hem; de focus gaat terug naar de knop. */
(function () {
  var knop = document.querySelector("[data-uitlegknop]");
  var blok = document.getElementById("uitleg");
  if (!knop || !blok) return;
  knop.setAttribute("role", "button");
  function zet(open) {
    blok.classList.toggle("uitleg--open", open);
    knop.setAttribute("aria-expanded", open ? "true" : "false");
  }
  zet(location.hash === "#uitleg");
  if (location.hash === "#uitleg") history.replaceState(null, "", location.pathname + location.search);
  knop.addEventListener("click", function (e) {
    e.preventDefault();
    zet(knop.getAttribute("aria-expanded") !== "true");
  });
  knop.addEventListener("keydown", function (e) {   // role=button: ook spatie
    if (e.key === " ") { e.preventDefault(); knop.click(); }
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || knop.getAttribute("aria-expanded") !== "true") return;
    if (e.target !== knop && !blok.contains(e.target)) return;
    zet(false);
    knop.focus();
  });
})();

/* Keuzebalk (0.21.0): schuift een balk (te veel vakjes voor de breedte), dan staat het gekozen vakje in beeld.
   0.24.2: ook de tabbladen (vijf tabbladen passen niet op 390 px). */
(function () {
  document.querySelectorAll(".segment, .keuzeknoppen__rij, .tabbladen").forEach(function (balk) {
    if (balk.scrollWidth <= balk.clientWidth) return;
    var k = balk.querySelector('[aria-current="true"], [aria-current="page"], input:checked');
    if (!k) return;
    var vak = k.closest("a, label") || k, b = balk.getBoundingClientRect(), r = vak.getBoundingClientRect();
    balk.scrollLeft += r.left - b.left - (b.width - r.width) / 2;
  });
})();

/* Wie-rij (0.22.0): de chips zijn links met role=button; spatie werkt dan als Enter. */
document.addEventListener("keydown", function (e) {
  if (e.key !== " " || !e.target.closest || !e.target.closest("[data-wierij] a[role=button]")) return;
  e.preventDefault();
  e.target.click();
});

/* Wiekaart (0.26.0; 0.26.1: ook voor rijen die later bijladen, en meer knoppen voor één kaartje): het kaartje onder
   (of boven) de zichtbare knop zetten, binnen het scherm; met een muis ook openen bij hover na 150 ms en weer sluiten
   als de muis knop en kaartje verlaat. Tikken, Enter en Esc doet de Popover-API zelf. */
(function () {
  if (!HTMLElement.prototype.hasOwnProperty("popover")) return;
  function knopVan(kaart) {
    var knoppen = document.querySelectorAll('[data-wiekaart][popovertarget="' + kaart.id + '"]');
    for (var i = 0; i < knoppen.length; i++) if (knoppen[i].getClientRects().length) return knoppen[i];
    return null;
  }
  document.addEventListener("toggle", function (e) {
    var kaart = e.target;
    if (e.newState !== "open" || !kaart.classList || !kaart.classList.contains("wiekaart")) return;
    var knop = knopVan(kaart);
    if (!knop) return;
    var r = knop.getBoundingClientRect(), k = kaart.getBoundingClientRect(), rand = 16;
    var links = Math.min(Math.max(rand, r.left), window.innerWidth - k.width - rand);
    var boven = r.bottom + 6 + k.height > window.innerHeight - rand ? r.top - 6 - k.height : r.bottom + 6;
    kaart.style.left = links + "px"; kaart.style.top = Math.max(rand, boven) + "px";
  }, true);
  if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
  var open = null, dicht = null;
  function kaartBij(el) {
    var knop = el.closest && el.closest("[data-wiekaart]");
    if (knop) return document.getElementById(knop.getAttribute("popovertarget"));
    return el.closest ? el.closest(".wiekaart") : null;
  }
  document.addEventListener("pointerover", function (e) {
    var kaart = kaartBij(e.target);
    if (!kaart || e.pointerType !== "mouse") return;
    clearTimeout(dicht);
    if (!kaart.matches(":popover-open")) { clearTimeout(open); open = setTimeout(function () { kaart.showPopover(); }, 150); }
  });
  document.addEventListener("pointerout", function (e) {
    var kaart = kaartBij(e.target);
    if (!kaart || (e.relatedTarget && kaartBij(e.relatedTarget) === kaart)) return;
    clearTimeout(open);
    dicht = setTimeout(function () { if (kaart.matches(":popover-open")) kaart.hidePopover(); }, 200);
  });
})();

/* Verversen (0.30.0, uit Scrobble Road H14): een element met data-vers="<url>" haalt elke minuut (data-vers-elke,
   in seconden, minstens 15) dat fragment op. Niet als het tabblad verborgen is; bij terugkomen meteen één keer.
   - data-vers-modus="vervang" (standaard): de inhoud wordt die van het fragment.
   - "aanvul": regels met een nieuwe data-sleutel komen bovenaan (vóór de eerste regel met data-sleutel); een regel
     met een sleutel die er al staat, wordt bijgewerkt. Het script stuurt ?na=<hoogste data-ts> mee. Regels met
     data-vers-tijdelijk (bijv. "nu bezig") gaan eerst weg; het fragment levert ze opnieuw als ze er nog zijn.
   - Een app kan een eigen modus inhaken: HenkVers.modus("naam", function (element, fragment, licht) { … }).
   Een nieuwe regel licht even op (.vers--nieuw; niet bij prefers-reduced-motion). Staat de lijst deels boven beeld,
   dan schuift de pagina mee zodat wat je leest blijft staan. Geen aria-live (elke minuut voorlezen is lawaai); de
   focus blijft waar hij was. Mislukt ophalen, dan gewoon de volgende keer opnieuw. Zonder script: de pagina zoals hij
   geladen werd. Server: app/vers.py. */
(function () {
  "use strict";
  var modi = {};
  window.HenkVers = { modus: function (naam, fn) { modi[naam] = fn; } };
  if (!window.fetch || !window.DOMParser) return;
  var stil = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function kinderen(el) { return Array.prototype.slice.call(el.children); }
  function licht(el) { if (!stil && el.classList) el.classList.add("vers--nieuw"); }
  function zoek(el, sleutel) {
    return kinderen(el).filter(function (k) { return k.getAttribute("data-sleutel") === sleutel; })[0] || null;
  }
  function hoogste(el) {
    var h = 0;
    Array.prototype.forEach.call(el.querySelectorAll("[data-ts]"), function (k) { h = Math.max(h, parseInt(k.getAttribute("data-ts"), 10) || 0); });
    return h;
  }
  function anker(el) {           // de eerste regel die (deels) in beeld is, met zijn plek
    var k = kinderen(el);
    for (var i = 0; i < k.length; i++) { var top = k[i].getBoundingClientRect().top; if (top >= 0) return { el: k[i], top: top }; }
    return null;
  }

  modi.vervang = function (el, nieuw) {
    var oud = {}, focus = document.activeElement, sleutel = null;
    kinderen(el).forEach(function (k) { var s = k.getAttribute("data-sleutel"); if (s) oud[s] = 1; if (k.contains(focus)) sleutel = s; });
    el.innerHTML = nieuw.innerHTML;
    kinderen(el).forEach(function (k) { var s = k.getAttribute("data-sleutel"); if (s && !oud[s]) licht(k); });
    if (sleutel) {               // de focus stond op een regel die nog bestaat: daar blijven
      var terug = zoek(el, sleutel), doel = terug && (terug.querySelector("a, button") || terug);
      if (doel) { if (doel === terug) terug.setAttribute("tabindex", "-1"); doel.focus({ preventScroll: true }); }
    }
  };
  modi.aanvul = function (el, nieuw) {
    Array.prototype.forEach.call(el.querySelectorAll(":scope > [data-vers-tijdelijk]"), function (k) { k.remove(); });
    var plek = kinderen(el).filter(function (k) { return k.hasAttribute("data-sleutel"); })[0] || null;
    kinderen(nieuw).forEach(function (k) {
      var s = k.getAttribute("data-sleutel");
      if (!s) return;
      var kopie = document.importNode(k, true), er = zoek(el, s);
      if (er) { er.replaceWith(kopie); return; }
      el.insertBefore(kopie, plek);
      if (!k.hasAttribute("data-vers-tijdelijk")) licht(kopie);
    });
  };

  function start(el) {
    var bezig = false, klok = null;
    var elke = Math.max(15, parseInt(el.getAttribute("data-vers-elke"), 10) || 60) * 1000;
    var modus = el.getAttribute("data-vers-modus") || "vervang";
    function haal() {
      if (bezig || document.hidden) return;
      bezig = true;
      var url = el.getAttribute("data-vers");
      if (modus !== "vervang") url += (url.indexOf("?") < 0 ? "?" : "&") + "na=" + hoogste(el);
      fetch(url, { credentials: "same-origin", cache: "no-store" })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
        .then(function (html) {
          var nieuw = new DOMParser().parseFromString(html, "text/html").body.firstElementChild;
          if (!nieuw || !modi[modus]) return;
          var a = el.getBoundingClientRect().top < 0 ? anker(el) : null;
          modi[modus](el, nieuw, licht);
          if (a && a.el.isConnected) window.scrollBy(0, a.el.getBoundingClientRect().top - a.top);
        })
        .catch(function () { /* volgende keer opnieuw */ })
        .then(function () { bezig = false; });
    }
    function plan() { clearInterval(klok); klok = document.hidden ? null : setInterval(haal, elke); }
    document.addEventListener("visibilitychange", function () { if (!document.hidden) haal(); plan(); });
    plan();
  }
  // na DOMContentLoaded: dan kan een app-script dat later in de pagina staat eerst een eigen modus inhaken
  function alles() { Array.prototype.forEach.call(document.querySelectorAll("[data-vers]"), start); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", alles); else setTimeout(alles, 0);
})();

/* Onderdelen die je opnieuw kunt starten (0.34.0): henk.start(el) zet meerkeuze, bewerkveld en tabblokken aan in el
   (ook el zelf). Gebruikt na het vervangen van HTML, bijvoorbeeld een bewerkveld na opslaan. henk.zeg(tekst) leest
   een korte melding voor (schermlezers). */
(function () {
  "use strict";
  var henk = window.henk = window.henk || {};
  henk.starters = henk.starters || [];
  henk.start = function (el) {
    henk.starters.forEach(function (s) {
      var sel = s[0], f = s[1];
      if (el.matches && el.matches(sel)) f(el);
      Array.prototype.forEach.call(el.querySelectorAll(sel), f);
    });
  };
  henk.onderdeel = function (sel, f) {
    var eenmaal = function (el) { if (el.hasAttribute("data-gestart")) return; el.setAttribute("data-gestart", ""); f(el); };
    henk.starters.push([sel, eenmaal]);
    Array.prototype.forEach.call(document.querySelectorAll(sel), eenmaal);
  };
  var stem = null;
  henk.zeg = function (tekst) {
    if (!stem) { stem = document.createElement("div"); stem.className = "onzichtbaar"; stem.setAttribute("aria-live", "polite"); document.body.appendChild(stem); }
    stem.textContent = ""; setTimeout(function () { stem.textContent = tekst; }, 50);
  };
})();

/* Meerkeuze (0.34.0): dropdown met vinkjes. De vinkjes uit de macro blijven de bron van waarheid (ze gaan met het
   formulier mee); het script verbergt ze en zet er een knop (dicht: de keuzes op één regel) en een paneel (zoekveld,
   lijst met vinkjes, Klaar) voor. Bij openen staan de gekozen opties bovenaan; tijdens het kiezen blijft de volgorde.
   Toetsen: op de knop Enter, spatie of ↓ opent; in het paneel typen = zoeken, ↓/↑ door de lijst, spatie of Enter
   vinkt, Esc sluit en zet de focus terug op de knop. ARIA: listbox met aria-multiselectable. */
(function () {
  "use strict";
  var teller = 0;
  function maak(tag, klasse, tekst) {
    var el = document.createElement(tag);
    if (klasse) el.className = klasse;
    if (tekst != null) el.textContent = tekst;
    return el;
  }

  function meerkeuze(veld) {
    var nr = ++teller;
    var vinkjes = veld.querySelector(".meerkeuze__vinkjes");
    var legend = veld.querySelector("legend");
    var nieuwVeld = veld.querySelector(".meerkeuze__nieuw");
    var naam = ((vinkjes && vinkjes.querySelector("input[type=checkbox]")) || nieuwVeld || {}).name;
    if (!vinkjes || !naam || !legend) return;
    if (nieuwVeld) nieuwVeld.remove();                 // met script komen nieuwe waarden via de lijst
    var vrij = veld.hasAttribute("data-vrij");
    var bron = veld.getAttribute("data-bron");
    var zoekbron = veld.getAttribute("data-zoekbron");
    var zoekMet = (veld.getAttribute("data-zoek-met") || "").split(/\s+/).filter(Boolean);
    var plaatshouder = veld.getAttribute("data-plaatshouder") || "Kies…";
    if (!legend.id) legend.id = "mk" + nr + "-label";
    veld.classList.add("is-actief");

    var opties = [], bekend = {};
    function voeg(waarde, tekst, klasse, meta, groep) {
      if (bekend[waarde]) return bekend[waarde];
      var o = bekend[waarde] = { waarde: waarde, tekst: tekst || waarde, klasse: klasse || "", meta: meta || "", groep: groep || "" };
      opties.push(o);
      return o;
    }
    function rij(r) {                                  // [waarde, tekst] of { waarde, tekst, meta, groep } of "waarde"
      if (Array.isArray(r)) return voeg(String(r[0]), String(r[1] == null ? r[0] : r[1]));
      if (r && typeof r === "object") return voeg(String(r.waarde), String(r.tekst || r.waarde), r.klasse || "", r.meta ? String(r.meta) : "", r.groep || "");
      return voeg(String(r), String(r));
    }
    Array.prototype.forEach.call(vinkjes.querySelectorAll(".meerkeuze__vinkje"), function (l) {
      var i = l.querySelector("input"), t = l.querySelector(".meerkeuze__tekst"), m = l.querySelector(".meerkeuze__meta");
      voeg(i.value, t ? t.textContent.trim() : i.value, l.className.replace("meerkeuze__vinkje", "").trim(), m ? m.textContent.trim() : "",
           l.getAttribute("data-groep") || "");
    });
    function vinkje(waarde) {
      return Array.prototype.filter.call(vinkjes.querySelectorAll("input[type=checkbox]"), function (i) { return i.value === waarde; })[0];
    }
    function gekozen() { return opties.filter(function (o) { var v = vinkje(o.waarde); return v && v.checked; }); }
    function zet(o, aan) {
      var v = vinkje(o.waarde);
      if (!v) {
        var l = maak("label", "meerkeuze__vinkje");
        v = maak("input"); v.type = "checkbox"; v.name = naam; v.value = o.waarde;
        l.appendChild(v); l.appendChild(maak("span", "meerkeuze__tekst", o.tekst));
        vinkjes.appendChild(l);
      }
      v.checked = aan;
      tekenKnop();
      veld.dispatchEvent(new Event("change", { bubbles: true }));
    }

    var knop = maak("button", "meerkeuze__knop");
    knop.type = "button"; knop.id = "mk" + nr + "-knop";
    knop.setAttribute("aria-haspopup", "listbox"); knop.setAttribute("aria-expanded", "false");
    knop.setAttribute("aria-labelledby", legend.id + " " + knop.id);
    var samenvatting = maak("span", "meerkeuze__samenvatting");
    var pijl = maak("span", "meerkeuze__pijl"); pijl.setAttribute("aria-hidden", "true");
    knop.appendChild(samenvatting); knop.appendChild(pijl);
    var paneel = maak("div", "meerkeuze__paneel"); paneel.hidden = true;
    var lijstId = "mk" + nr + "-lijst";
    var zoek = maak("input", "meerkeuze__zoek");
    zoek.type = "text"; zoek.autocomplete = "off"; zoek.placeholder = vrij ? "Zoek of typ iets nieuws…" : "Zoeken…";
    zoek.setAttribute("role", "combobox"); zoek.setAttribute("aria-autocomplete", "list");
    zoek.setAttribute("aria-expanded", "true"); zoek.setAttribute("aria-controls", lijstId);
    zoek.setAttribute("aria-label", legend.textContent.trim() + ": zoeken");
    var lijst = maak("ul", "meerkeuze__lijst");
    lijst.id = lijstId; lijst.setAttribute("role", "listbox"); lijst.setAttribute("aria-multiselectable", "true");
    lijst.setAttribute("aria-labelledby", legend.id);
    var klaarRij = maak("div", "meerkeuze__klaar");
    var klaar = maak("button", "knop knop--klein knop--stil", "Klaar"); klaar.type = "button";
    klaarRij.appendChild(klaar);
    paneel.appendChild(zoek); paneel.appendChild(lijst); paneel.appendChild(klaarRij);
    veld.insertBefore(knop, vinkjes); veld.insertBefore(paneel, vinkjes);

    function tekenKnop() {
      var g = gekozen();
      samenvatting.classList.toggle("meerkeuze__samenvatting--leeg", !g.length);
      if (!g.length) { samenvatting.textContent = plaatshouder; return; }
      var tekst = g.slice(0, 2).map(function (o) { return o.tekst; }).join(", ");
      samenvatting.textContent = tekst + (g.length > 2 ? " +" + (g.length - 2) : "");
      knop.title = g.map(function (o) { return o.tekst; }).join(", ");
    }

    var volgorde = [], zichtbaar = [], actief = -1, pijlen = false;
    function maakVolgorde() {
      var g = gekozen();
      volgorde = g.concat(opties.filter(function (o) { return g.indexOf(o) < 0; }));
    }
    function teken() {
      var q = zoek.value.trim().toLowerCase();
      lijst.textContent = ""; zichtbaar = [];
      var gk = gekozen(), heeftGroepen = opties.some(function (o) { return o.groep; });
      var vorigeKop = null, n = 0;
      volgorde.forEach(function (o) {
        if (q && o.tekst.toLowerCase().indexOf(q) < 0 && o.groep.toLowerCase().indexOf(q) !== 0) return;   // groep: alleen het begin
        var eerst = volgorde.indexOf(o) < gk.length && !q;      // het blok 'gekozen' bovenaan (alleen zonder zoekterm)
        var kop = heeftGroepen ? (eerst ? "Gekozen" : o.groep) : "";
        if (kop && kop !== vorigeKop) {
          var k = maak("li", "meerkeuze__kopje", kop); k.setAttribute("role", "presentation"); lijst.appendChild(k);
          vorigeKop = kop;
        }
        var li = maak("li", "meerkeuze__optie" + (o.klasse ? " " + o.klasse : ""));
        li.id = "mk" + nr + "-o" + (n++); li.setAttribute("role", "option");
        li.setAttribute("aria-selected", gk.indexOf(o) >= 0 ? "true" : "false");
        li._optie = o;
        var vak = maak("span", "meerkeuze__vak"); vak.setAttribute("aria-hidden", "true");
        li.appendChild(vak); li.appendChild(maak("span", "meerkeuze__tekst", o.tekst));
        if (o.meta) li.appendChild(maak("span", "meerkeuze__meta", o.meta));
        lijst.appendChild(li); zichtbaar.push(li);
      });
      var ruw = zoek.value.trim();
      if (vrij && ruw && !opties.some(function (o) { return o.tekst.toLowerCase() === ruw.toLowerCase(); })) {
        var nieuw = maak("li", "meerkeuze__optie meerkeuze__optie--nieuw", "+ Nieuw: “" + ruw + "”");
        nieuw.id = "mk" + nr + "-nieuw"; nieuw.setAttribute("role", "option"); nieuw.setAttribute("aria-selected", "false");
        nieuw._nieuw = ruw;
        lijst.appendChild(nieuw); zichtbaar.push(nieuw);
      }
      if (!zichtbaar.length) {
        var leeg = maak("li", "meerkeuze__optie meerkeuze__optie--leeg", q ? "Niets gevonden" : "Geen keuzes");
        leeg.setAttribute("role", "presentation"); lijst.appendChild(leeg);
      }
      if (actief >= zichtbaar.length) actief = zichtbaar.length - 1;
      markeer();
    }
    function markeer() {
      zichtbaar.forEach(function (li, i) { li.classList.toggle("is-actief", i === actief); });
      if (actief >= 0 && zichtbaar[actief]) {
        zoek.setAttribute("aria-activedescendant", zichtbaar[actief].id);
        zichtbaar[actief].scrollIntoView({ block: "nearest" });
      } else zoek.removeAttribute("aria-activedescendant");
    }
    function kies(li) {
      if (!li) return;
      if (li._nieuw) {
        var o = voeg(li._nieuw, li._nieuw);
        volgorde.push(o); zet(o, true); zoek.value = ""; actief = -1;
        henkZeg(o.tekst + " toegevoegd");
      } else if (li._optie) {
        var aan = li.getAttribute("aria-selected") !== "true";
        zet(li._optie, aan);
        henkZeg(li._optie.tekst + (aan ? " gekozen" : " uit"));
      }
      teken();
    }
    function henkZeg(t) { if (window.henk && window.henk.zeg) window.henk.zeg(t); }
    var bronGeladen = false;
    function laadBron() {
      if (!bron || bronGeladen || !window.fetch) return;
      bronGeladen = true;
      fetch(bron, { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (rijen) {
        (rijen || []).forEach(function (r) { var o = rij(r); if (volgorde.indexOf(o) < 0) volgorde.push(o); });
        if (!paneel.hidden) teken();
      }).catch(function () { bronGeladen = false; });
    }
    var zoekKlok = null, zoekNr = 0;
    function zoekBron() {
      if (!zoekbron || !window.fetch) return;
      var q = zoek.value.trim();
      clearTimeout(zoekKlok);
      if (!q) return;
      zoekKlok = setTimeout(function () {
        var nu = ++zoekNr, params = new URLSearchParams({ q: q });
        var form = veld.closest("form");
        zoekMet.forEach(function (n) { if (form) new FormData(form).getAll(n).forEach(function (w) { params.append(n, w); }); });
        fetch(zoekbron + (zoekbron.indexOf("?") < 0 ? "?" : "&") + params, { credentials: "same-origin" })
          .then(function (r) { return r.json(); })
          .then(function (rijen) {
            if (nu !== zoekNr) return;
            (rijen || []).forEach(function (r) { var o = rij(r); if (volgorde.indexOf(o) < 0) volgorde.push(o); });
            if (!paneel.hidden) teken();
          }).catch(function () {});
      }, 200);
    }
    function open() {
      if (!paneel.hidden) return;
      maakVolgorde(); zoek.value = ""; actief = -1; pijlen = false;
      paneel.hidden = false; knop.setAttribute("aria-expanded", "true");
      teken(); zoek.focus(); laadBron();
    }
    function sluit(focus) {
      if (paneel.hidden) return;
      paneel.hidden = true; knop.setAttribute("aria-expanded", "false");
      if (focus) knop.focus();
    }
    knop.addEventListener("click", function () { if (paneel.hidden) open(); else sluit(true); });
    knop.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); open(); }
    });
    zoek.addEventListener("input", function () { actief = zoek.value.trim() ? 0 : -1; pijlen = false; teken(); zoekBron(); });
    zoek.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { e.preventDefault(); actief = Math.min(actief + 1, zichtbaar.length - 1); pijlen = true; markeer(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); actief = Math.max(actief - 1, 0); pijlen = true; markeer(); }
      else if (e.key === "Enter") { e.preventDefault(); if (actief >= 0) kies(zichtbaar[actief]); else if (zichtbaar.length === 1) kies(zichtbaar[0]); }
      else if (e.key === " " && pijlen && actief >= 0) { e.preventDefault(); kies(zichtbaar[actief]); }
      else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); sluit(true); }
      else if (e.key === "Tab") sluit(false);
      else if (e.key.length === 1) pijlen = false;        // typen = zoeken; spatie hoort dan bij de zoektekst
    });
    paneel.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); sluit(true); }
    });
    lijst.addEventListener("mousedown", function (e) { e.preventDefault(); });     // focus blijft in het zoekveld
    lijst.addEventListener("click", function (e) {
      var li = e.target.closest("[role=option]");
      if (li) { actief = zichtbaar.indexOf(li); kies(li); zoek.focus(); }
    });
    klaar.addEventListener("click", function () { sluit(true); });
    veld.addEventListener("focusout", function (e) { if (e.relatedTarget && !veld.contains(e.relatedTarget)) sluit(false); });
    document.addEventListener("click", function (e) { if (e.target.isConnected && !veld.contains(e.target)) sluit(false); });
    var form = veld.closest("form");
    if (form) form.addEventListener("reset", function () { setTimeout(function () { tekenKnop(); if (!paneel.hidden) teken(); }, 0); });
    tekenKnop();
  }

  if (window.henk && window.henk.onderdeel) window.henk.onderdeel("[data-meerkeuze]", meerkeuze);
})();

/* Bewerkveld (0.34.0): veld met potlood. Het potlood opent de invoer (zonder script een link ?bewerk=<id>); Enter
   slaat op (bij een tekstvak Ctrl/Cmd+Enter), Esc annuleert en zet de focus terug op het potlood. Opslaan: fetch met
   X-Snel: 1; het antwoord {"ok", "html", "bijwerken"} vervangt het veld en de afhankelijke stukken (app/bewerken.py).
   Bij {"ok": false, "melding"} blijft het veld open met de melding. Lukt fetch niet, dan een gewone POST. */
(function () {
  "use strict";
  var henk = window.henk;
  if (!henk || !henk.onderdeel) return;
  function vervang(el, html) {
    var t = document.createElement("template");
    t.innerHTML = (html || "").trim();
    var nieuw = t.content.firstElementChild;
    if (!nieuw) return null;
    el.replaceWith(t.content);
    henk.start(nieuw);
    return nieuw;
  }
  function bewerkveld(veld) {
    var rust = veld.querySelector(".bewerkveld__rust"), vorm = veld.querySelector(".bewerkveld__vorm");
    var terug = veld.querySelector(".bewerkveld__terug"), fout = veld.querySelector(".bewerkveld__fout");
    var potlood = veld.querySelector("[data-bewerk]"), annuleer = vorm && vorm.querySelector("[data-annuleer]");
    if (!rust || !vorm || !potlood) return;
    function invoer() { return vorm.querySelector("textarea, select, input:not([type=hidden]), .meerkeuze__knop"); }
    function bewerk() {
      rust.hidden = true; if (terug) terug.hidden = true;
      vorm.hidden = false; veld.classList.add("is-bewerken");
      var i = invoer();
      if (i) { i.focus(); if (i.tagName === "INPUT" && i.select) i.select(); }
    }
    function stop(focus) {
      vorm.reset(); fout.hidden = true;
      vorm.hidden = true; rust.hidden = false; if (terug) terug.hidden = false;
      veld.classList.remove("is-bewerken");
      if (focus) potlood.focus();
    }
    function klaar(bezig) {
      veld.classList.toggle("is-bezig", bezig);
      if (bezig) veld.setAttribute("aria-busy", "true"); else veld.removeAttribute("aria-busy");
    }
    function verstuur(form) {
      if (!window.fetch) { form.submit(); return; }
      klaar(true); fout.hidden = true;
      fetch(form.action, { method: "POST", body: new FormData(form), credentials: "same-origin",
                           headers: { "X-Snel": "1", "Accept": "application/json" } })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (!d || !d.ok) {
            klaar(false);
            if (form !== vorm) bewerk();
            fout.textContent = (d && d.melding) || "Opslaan is niet gelukt.";
            fout.hidden = false;
            var i = invoer(); if (i) i.focus();
            return;
          }
          Object.keys(d.bijwerken || {}).forEach(function (sel) {
            var el = document.querySelector(sel); if (el) vervang(el, d.bijwerken[sel]);
          });
          var nieuw = vervang(veld, d.html);
          if (!nieuw) { location.reload(); return; }
          var p = nieuw.querySelector("[data-bewerk]"); if (p) p.focus();
          nieuw.classList.add("is-opgeslagen");
          setTimeout(function () { nieuw.classList.remove("is-opgeslagen"); }, 1600);
          henk.zeg("Opgeslagen");
        })
        .catch(function () { klaar(false); form.submit(); });
    }
    potlood.addEventListener("click", function (e) { e.preventDefault(); bewerk(); });
    if (annuleer) annuleer.addEventListener("click", function (e) { e.preventDefault(); stop(true); });
    vorm.addEventListener("submit", function (e) { e.preventDefault(); verstuur(vorm); });
    if (terug) terug.addEventListener("submit", function (e) { e.preventDefault(); verstuur(terug); });
    vorm.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { e.preventDefault(); stop(true); }
      else if (e.key === "Enter" && e.target.tagName === "TEXTAREA" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); verstuur(vorm); }
    });
    if (!vorm.hidden) { veld.classList.add("is-bewerken"); }        // geopend via ?bewerk= (link zonder script)
  }
  henk.onderdeel("[data-bewerkveld]", bewerkveld);
})();

/* Tabblokken (0.34.0): vanaf 720 px een tabbalk (←/→, Home/End; de actieve tab in de url als #id), smaller
   uitklapblokken met alleen het actieve blok open. Een #anker binnen een blok opent dat blok. */
(function () {
  "use strict";
  var henk = window.henk;
  if (!henk || !henk.onderdeel) return;
  var mq = window.matchMedia ? window.matchMedia("(min-width: 720px)") : null;
  function tabblokken(el) {
    var balk = el.querySelector(".tabblokken__balk");
    var tabs = balk ? Array.prototype.slice.call(balk.querySelectorAll("[role=tab]")) : [];
    var blokken = Array.prototype.filter.call(el.children, function (c) { return c.classList.contains("tabblokken__blok"); });
    if (!tabs.length || tabs.length !== blokken.length || !mq) return;
    var actief = null;
    function index(id) { for (var i = 0; i < blokken.length; i++) if (blokken[i].id === id) return i; return -1; }
    function uitHash() {
      var id = decodeURIComponent(location.hash.slice(1));
      if (!id) return null;
      if (index(id) >= 0) return id;
      var doel = document.getElementById(id);
      var blok = doel && doel.closest(".tabblokken__blok");
      return blok && blokken.indexOf(blok) >= 0 ? blok.id : null;
    }
    function kies(id, focus, url) {
      var i = index(id); if (i < 0) return;
      actief = id;
      tabs.forEach(function (t, j) { t.setAttribute("aria-selected", j === i ? "true" : "false"); t.tabIndex = j === i ? 0 : -1; });
      blokken.forEach(function (b, j) { b.classList.toggle("is-actief", j === i); });
      if (focus) tabs[i].focus();
      if (url && history.replaceState) history.replaceState(null, "", "#" + id);
    }
    function stand() {
      var breed = mq.matches;
      el.classList.toggle("is-tabs", breed);
      balk.hidden = !breed;
      blokken.forEach(function (b) {
        var inh = b.querySelector(".tabblokken__inhoud");
        if (breed) { b.open = true; inh.setAttribute("role", "tabpanel"); inh.tabIndex = 0; }
        else { inh.removeAttribute("role"); inh.removeAttribute("tabindex"); b.open = b.id === actief; }
      });
    }
    kies(uitHash() || blokken[0].id, false, false);
    stand();
    if (mq.addEventListener) mq.addEventListener("change", stand); else if (mq.addListener) mq.addListener(stand);
    tabs.forEach(function (t, i) { t.addEventListener("click", function () { kies(blokken[i].id, false, true); }); });
    balk.addEventListener("keydown", function (e) {
      var i = index(actief), n = blokken.length, j = null;
      if (e.key === "ArrowRight") j = (i + 1) % n;
      else if (e.key === "ArrowLeft") j = (i - 1 + n) % n;
      else if (e.key === "Home") j = 0;
      else if (e.key === "End") j = n - 1;
      if (j === null) return;
      e.preventDefault(); kies(blokken[j].id, true, true);
    });
    blokken.forEach(function (b) {
      b.addEventListener("toggle", function () {
        if (mq.matches || !b.open) return;
        actief = b.id; blokken.forEach(function (x, j) { x.classList.toggle("is-actief", x === b); tabs[j].setAttribute("aria-selected", x === b ? "true" : "false"); tabs[j].tabIndex = x === b ? 0 : -1; });
        if (history.replaceState) history.replaceState(null, "", "#" + b.id);
      });
    });
    window.addEventListener("hashchange", function () {
      var id = uitHash(); if (!id) return;
      kies(id, false, false);
      if (!mq.matches) blokken.forEach(function (b) { if (b.id === id) b.open = true; });
    });
  }
  henk.onderdeel("[data-tabblokken]", tabblokken);
})();

/* Boomhut: de boom schalen naar de breedte van het scherm, en Wie woont er? als dialoog ---------------------- */
(function () {
  var MAX = 1.25;   // niet groter dan dit: anders wordt het plaatje vaag
  function schaal() {
    document.querySelectorAll("[data-boom]").forEach(function (b) {
      if (!b.offsetParent && getComputedStyle(b).display === "none") return;
      var breed = parseFloat(b.getAttribute("data-boom")), ruimte = b.parentElement.clientWidth;
      var cs = getComputedStyle(b.parentElement);
      ruimte -= parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight);
      b.style.setProperty("--boom-schaal", Math.min(MAX, ruimte / breed).toFixed(4));
    });
  }
  var wacht;
  window.addEventListener("resize", function () { clearTimeout(wacht); wacht = setTimeout(schaal, 60); });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", schaal); else schaal();

  function hussel(veld) {
    var items = Array.prototype.slice.call(veld.children);
    for (var i = items.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = items[i]; items[i] = items[j]; items[j] = t; }
    items.forEach(function (li) {
      li.className = li.className.replace(/bewoner--d\d/, "bewoner--d" + (1 + Math.floor(Math.random() * 5)));
      li.style.animation = "none"; veld.appendChild(li); void li.offsetWidth; li.style.animation = "";
    });
  }
  document.addEventListener("click", function (e) {
    var d = document.querySelector("[data-bewoners]");
    if (!d || !d.showModal) return;
    var open = e.target.closest("[data-bewoners-open]");
    if (open) { e.preventDefault(); hussel(d.querySelector("[data-bewoners-veld]")); d.showModal(); return; }
    if (e.target.closest("[data-bewoners-sluit]") || e.target === d) { d.close(); return; }
    if (e.target.closest("[data-bewoners-hussel]")) hussel(d.querySelector("[data-bewoners-veld]"));
  });
})();

/* Inloggen met plaatjes (0.39.0): wachten op een ouder. Elke 3 seconden kijken; zodra de ouder iets besliste,
   laadt de pagina opnieuw (de server logt dan in of laat zien dat het nee was). */
(function () {
  var el = document.querySelector("[data-wacht]");
  if (!el || !window.fetch) return;
  var url = el.getAttribute("data-wacht");
  function kijk() {
    fetch(url, { credentials: "same-origin", headers: { "Accept": "application/json" } })
      .then(function (r) { return r.json(); })
      .then(function (d) { if (d.status !== "wacht") location.reload(); else setTimeout(kijk, 3000); })
      .catch(function () { setTimeout(kijk, 6000); });
  }
  setTimeout(kijk, 3000);
})();
