"use strict";
const one = (selector) => document.querySelector(selector);
const all = (selector) => [...document.querySelectorAll(selector)];

one("#menu")?.addEventListener("click", () => one("#sidebar").classList.toggle("open"));
one("#back")?.addEventListener("click", () => history.back());
one("#show")?.addEventListener("click", (e) => {
  const input = one("#password");
  const showing = input.type === "password";
  input.type = showing ? "text" : "password";
  e.currentTarget.setAttribute("aria-label", showing ? "Hide password" : "Show password");
  const use = e.currentTarget.querySelector("use");
  use.setAttribute("href", use.getAttribute("href").split("#")[0] + (showing ? "#eye-off" : "#eye"));
});
all("time").forEach((t) => {
  t.textContent = new Date(t.dateTime).toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
});
all("[data-dialog]").forEach(
  (btn) => (btn.onclick = () => document.getElementById(btn.dataset.dialog).showModal()),
);
all("[data-close]").forEach((btn) => (btn.onclick = () => btn.closest("dialog").close()));
all("form[data-confirm]").forEach((form) =>
  form.addEventListener("submit", (e) => {
    if (!confirm(form.dataset.confirm)) e.preventDefault();
  }),
);
const check = one("#check");
if (check) {
  const error = one("#formerror"),
    submit = check.querySelector("button[type=submit],button.primary");
  function switchSource() {
    const current = check.elements.source.value;
    all("[data-source]").forEach((panel) => {
      panel.hidden = panel.dataset.source !== current;
      panel
        .querySelectorAll("input,select,textarea")
        .forEach((input) => (input.disabled = panel.hidden));
    });
    submit.disabled = current === "saved" && !check.elements.resume_id;
    error.hidden = true;
  }
  all("[name=source]").forEach((input) => (input.onchange = switchSource));
  switchSource();
  const drop = one(".drop"),
    file = one("#upload");
  function checkSize() {
    file.setCustomValidity("");
    if (!file.files.length) return;
    const f = file.files[0];
    if (!f.size || f.size > 5 * 1024 * 1024 || !/\.(pdf|docx)$/i.test(f.name)) {
      file.setCustomValidity("Use a nonempty PDF or DOCX up to 5 MB.");
      file.reportValidity();
    }
    drop.querySelector("b").textContent = f.name;
  }
  file.onchange = checkSize;
  drop.ondragover = (e) => {
    e.preventDefault();
    drop.classList.add("drag");
  };
  drop.ondragleave = () => drop.classList.remove("drag");
  drop.ondrop = (e) => {
    e.preventDefault();
    drop.classList.remove("drag");
    if (e.dataTransfer.files.length !== 1) {
      error.hidden = false;
      error.textContent = "Drop one file at a time.";
      return;
    }
    file.files = e.dataTransfer.files;
    checkSize();
  };
  check.addEventListener("submit", async (e) => {
    e.preventDefault();
    submit.disabled = true;
    error.hidden = true;
    try {
      const response = await fetch(check.action, {
        method: "POST",
        body: new FormData(check),
        headers: { Accept: "application/json" },
      });
      if (!response.ok) throw Error((await response.json()).error || "Could not process this document.");
      if (response.redirected) location.assign(response.url);
      else throw Error("Unexpected response. Reload the page and try again.");
    } catch (err) {
      error.hidden = false;
      error.textContent = err.message;
      submit.disabled = false;
    }
  });
  window.addEventListener("pageshow", switchSource);
}
const letter = one("#letter");
if (letter) {
  function preview() {
    const selected = letter.elements.template.selectedOptions[0];
    one("#sign").style.color = selected.dataset.color;
    one("#sign").style.fontFamily = selected.value === "Classic" ? "Georgia,serif" : "inherit";
    one("#heading").style.textAlign = selected.dataset.center;
    one("#body").textContent = letter.elements.body.value;
  }
  letter.oninput = preview;
  preview();
}
