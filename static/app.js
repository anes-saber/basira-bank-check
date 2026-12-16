"use strict";

const ORDER = ["VERIFY NOW", "WATCH", "SAFE"];
const MAX_BYTES = 5_000_000;

const T = {
  en: {
    tagline: "See it before it happens", sub: "Each bank account, read from its movements: verify now, watch or safe.",
    title: "Bank accounts", account: "Account", status: "Status",
    "VERIFY NOW": "Verify now", "WATCH": "Watch", "SAFE": "Safe", "NOT ENOUGH DATA": "Not enough data",
    add: "Check an account (CSV file)", result: "Result", overview: "Overview", 
    drop: "Drop a CSV file here", browse: "Choose a file", demo: "Or try a demo account",
    checking: "Checking…",
    columns: "Columns: date, direction (in / out), amount, channel, other_party. One account per file.",
    big: "Choose a CSV file under 5 MB.",
    offline: "The server did not answer. Start it with: python3 server.py",
    note: "Made-up data. Safe means no alert. A person at the bank decides.",
  },
  fr: {
    tagline: "Voyez avant que ça arrive", sub: "Chaque compte bancaire, lu à partir de ses mouvements : à vérifier, à surveiller ou sûr.",
    title: "Comptes bancaires", account: "Compte", status: "Statut",
    "VERIFY NOW": "À vérifier", "WATCH": "À surveiller", "SAFE": "Sûr", "NOT ENOUGH DATA": "Données insuffisantes",
    add: "Vérifier un compte (fichier CSV)", result: "Résultat", overview: "Vue d’ensemble", 
    drop: "Déposez un fichier CSV ici", browse: "Choisir un fichier", demo: "Ou essayez un compte de démonstration",
    checking: "Vérification…",
    columns: "Colonnes : date, direction (in / out), amount, channel, other_party. Un seul compte par fichier.",
    big: "Choisissez un fichier CSV de moins de 5 Mo.",
    offline: "Le serveur n’a pas répondu. Démarrez-le avec : python3 server.py",
    note: "Données fictives. Sûr veut dire aucune alerte. Une personne de la banque décide.",
  },
  ar: {
    tagline: "شاهدها قبل أن تحدث", sub: "كل حساب بنكي يُقرأ من حركاته: تحقق الآن، للمراقبة، أو آمن.",
    title: "الحسابات البنكية", account: "الحساب", status: "الحالة",
    "VERIFY NOW": "تحقق الآن", "WATCH": "للمراقبة", "SAFE": "آمن", "NOT ENOUGH DATA": "بيانات غير كافية",
    add: "فحص حساب (ملف CSV)", result: "النتيجة", overview: "نظرة عامة", 
    drop: "أفلت ملف CSV هنا", browse: "اختر ملفًا", demo: "أو جرّب حسابًا تجريبيًا",
    checking: "جارٍ الفحص…",
    columns: "الأعمدة: date, direction (in / out), amount, channel, other_party. حساب واحد لكل ملف.",
    big: "اختر ملف CSV أقل من 5 ميجابايت.",
    offline: "لم يستجب الخادم. شغّله بـ: python3 server.py",
    note: "بيانات غير حقيقية. آمن تعني لا يوجد تنبيه. القرار لموظف البنك.",
  },
};

let lang = "en";
let accounts = [];
let outcome = null;

const t = (key) => T[lang][key] ?? T.en[key] ?? key;
const css = (status) => status.split(" ")[0].toLowerCase();
const $ = (id) => document.getElementById(id);

function tag(status) {
  const span = document.createElement("span");
  span.className = `tag ${css(status)}`;
  span.textContent = t(status);
  return span;
}

function renderCounts() {
  $("counts").replaceChildren(...ORDER.map((status) => {
    const cell = document.createElement("div");
    cell.className = `count ${css(status)}`;
    const n = document.createElement("b");
    n.textContent = accounts.filter((a) => a.status === status).length;
    const label = document.createElement("span");
    label.textContent = t(status);
    cell.append(n, label);
    return cell;
  }));
}

function renderRows() {
  $("rows").replaceChildren(...accounts.map(({ account, status }) => {
    const tr = document.createElement("tr");
    const name = document.createElement("td");
    const id = document.createElement("bdi");
    id.textContent = account;
    name.append(id);
    const cell = document.createElement("td");
    cell.append(tag(status));
    tr.append(name, cell);
    return tr;
  }));
}

function renderResult() {
  const box = $("result");
  if (!outcome) return box.replaceChildren();

  const file = document.createElement("span");
  file.className = "file";
  file.dir = "ltr";
  file.textContent = outcome.file;

  if (outcome.state === "busy") {
    const label = document.createElement("span");
    label.textContent = t("checking");
    return box.replaceChildren(label, file);
  }
  if (outcome.state === "error") {
    const err = document.createElement("span");
    err.className = "error";
    err.textContent = outcome.key ? t(outcome.key) : outcome.message;
    return box.replaceChildren(err, file);
  }
  const label = document.createElement("span");
  label.textContent = `${t("result")}:`;
  box.replaceChildren(label, tag(outcome.status), file);
}

function render() {
  const root = document.documentElement;
  root.lang = lang;
  root.dir = lang === "ar" ? "rtl" : "ltr";
  for (const node of document.querySelectorAll("[data-t]")) node.textContent = t(node.dataset.t);
  renderCounts();
  renderRows();
  renderResult();
}

async function check(name, text) {
  outcome = { state: "busy", file: name };
  $("drop").classList.add("busy");
  renderResult();
  try {
    const res = await fetch("api/check", {
      method: "POST",
      headers: { "Content-Type": "text/csv" },
      body: text,
    });
    const data = await res.json();
    outcome = data.error
      ? { state: "error", message: data.error, file: name }
      : { state: "done", status: data.status, file: name };
  } catch {
    outcome = { state: "error", key: "offline", file: name };
  }
  $("drop").classList.remove("busy");
  renderResult();
}

async function checkFile(file) {
  if (!file) return;
  if (file.size > MAX_BYTES) {
    outcome = { state: "error", key: "big", file: file.name };
    return renderResult();
  }
  await check(file.name, await file.text());
}

function wireDropZone() {
  const drop = $("drop");
  const input = $("file");

  $("browse").addEventListener("click", () => input.click());
  input.addEventListener("change", () => {
    checkFile(input.files[0]);
    input.value = "";
  });

  for (const type of ["dragenter", "dragover"]) {
    drop.addEventListener(type, (e) => {
      e.preventDefault();
      drop.classList.add("over");
    });
  }
  for (const type of ["dragleave", "drop"]) {
    drop.addEventListener(type, (e) => {
      e.preventDefault();
      if (type === "dragleave" && drop.contains(e.relatedTarget)) return;
      drop.classList.remove("over");
    });
  }
  drop.addEventListener("drop", (e) => checkFile(e.dataTransfer.files[0]));
  document.addEventListener("dragover", (e) => e.preventDefault());
  document.addEventListener("drop", (e) => e.preventDefault());
}

function renderChips() {
  $("chips").replaceChildren(...accounts.map(({ account }) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.dir = "ltr";
    chip.textContent = account;
    chip.addEventListener("click", async () => {
      const name = `${account}.csv`;
      try {
        const res = await fetch(`api/demo/${name}`);
        if (!res.ok) throw new Error();
        await check(name, await res.text());
      } catch {
        outcome = { state: "error", key: "offline", file: name };
        renderResult();
      }
    });
    return chip;
  }));
}

async function load() {
  try {
    const res = await fetch("api/accounts");
    accounts = (await res.json()).accounts;
  } catch {
    accounts = [];
    outcome = { state: "error", key: "offline", file: "" };
  }
  renderChips();
  render();
}

function wireLanguage() {
  const buttons = [...$("lang").children];
  const mark = () => buttons.forEach((b) => b.setAttribute("aria-pressed", b.dataset.lang === lang));
  const saved = localStorage.getItem("lang");
  const guess = (navigator.language || "en").slice(0, 2);
  lang = T[saved] ? saved : T[guess] ? guess : "en";
  mark();
  for (const button of buttons) {
    button.addEventListener("click", () => {
      lang = button.dataset.lang;
      localStorage.setItem("lang", lang);
      mark();
      render();
    });
  }
}

wireLanguage();
wireDropZone();
render();
load();
