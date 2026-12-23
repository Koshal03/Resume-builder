"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const editor = $("editor"),
    schema = JSON.parse($("schema").textContent);
  const rules = JSON.parse($("rules").textContent);
  const token = document.querySelector('meta[name="csrf-token"]').content;
  const sprite = document.querySelector("use").getAttribute("href").split("#")[0];
  let model = JSON.parse($("content").textContent),
    revision = Number(editor.dataset.revision);
  let saved = JSON.stringify(model),
    inflight = null,
    timer,
    lastChange = "",
    lastTime = 0;
  const undo = [],
    redo = [];
  const el = (tag, cls = "", text = "") => {
    const node = document.createElement(tag);
    node.className = cls;
    node.textContent = text;
    return node;
  };
  function icon(name) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg"),
      use = document.createElementNS(ns, "use");
    svg.setAttribute("class", "icon");
    svg.setAttribute("width", "17");
    svg.setAttribute("height", "17");
    use.setAttribute("href", sprite + "#" + name);
    svg.append(use);
    return svg;
  }
  function button(label, symbol, fn, cls = "plain", text = "") {
    const b = el("button", cls, text);
    b.type = "button";
    b.title = label;
    b.setAttribute("aria-label", label);
    b.prepend(icon(symbol));
    b.addEventListener("click", fn);
    return b;
  }
  function controls() {
    $("undo").disabled = !undo.length;
    $("redo").disabled = !redo.length;
  }
  function change(fn, field = "") {
    if (!field || lastChange !== field || Date.now() - lastTime > 800) {
      undo.push(JSON.stringify(model));
      if (undo.length > 70) undo.shift();
    }
    lastTime = Date.now();
    lastChange = field;
    redo.length = 0;
    fn();
    if (!field) render();
    queue();
  }
  function historyChange(from, to) {
    if (!from.length) return;
    to.push(JSON.stringify(model));
    model = JSON.parse(from.pop());
    lastChange = "";
    render();
    queue();
  }
  function queue() {
    controls();
    $("status").textContent = "Saving…";
    clearTimeout(timer);
    timer = setTimeout(save, 220);
  }
  async function save() {
    clearTimeout(timer);
    if (inflight) return (await inflight) && save();
    const payload = JSON.stringify(model);
    if (saved === payload) {
      $("status").textContent = "Saved";
      $("retry").hidden = true;
      $("status").classList.remove("danger");
      return true;
    }
    inflight = (async () => {
      try {
        const response = await fetch(editor.dataset.save, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": token,
            Accept: "application/json",
          },
          body: JSON.stringify({ revision, content: JSON.parse(payload) }),
        });
        const result = await response.json();
        if (!response.ok) throw Error(result.error || "Save failed.");
        saved = payload;
        revision = result.revision;
        // Server renders escaped plain text through the shared Jinja paper template.
        $("paper").innerHTML = result.html;
        checklist(result.missing);
        $("percent").textContent = result.progress + "% complete";
        const meter = editor.querySelector(".meter");
        meter.setAttribute("aria-valuenow", result.progress);
        meter.firstElementChild.style.width = result.progress + "%";
        $("status").textContent = saved === JSON.stringify(model) ? "Saved" : "Saving…";
        $("retry").hidden = true;
        $("status").classList.remove("danger");
        return true;
      } catch (err) {
        $("status").textContent = "Unsaved · " + err.message;
        $("status").classList.add("danger");
        $("retry").hidden = false;
        return false;
      } finally {
        inflight = null;
      }
    })();
    const success = await inflight;
    if (success && saved !== JSON.stringify(model)) return save();
    return success;
  }
  let expanded = new Set([0]);
  function inputField(label, key, placeholder, type, limit, object, unique) {
    const box = el("label", type === "textarea" ? "full" : "", label);
    const input = el(type === "textarea" ? "textarea" : "input");
    if (type !== "textarea") input.type = type;
    input.maxLength = limit;
    input.placeholder = placeholder;
    input.value = object[key] || "";
    input.name = unique;
    input.addEventListener("input", () =>
      change(() => {
        object[key] = input.value;
      }, unique),
    );
    box.append(input);
    return box;
  }
  function star() {
    return el("span", "required-star", " *");
  }
  function checklist(problems) {
    rules.missing = problems;
    $("missing").replaceChildren();
    $("readiness").textContent = problems.length
      ? problems.length + " left · Select an item to edit"
      : "Ready to download";
    document.querySelectorAll("[data-export]").forEach((a) => {
      a.dataset.url ||= a.getAttribute("href");
      a.setAttribute("aria-disabled", String(!!problems.length));
      if (problems.length) a.removeAttribute("href");
      else a.href = a.dataset.url;
      a.title = problems.length ? "Complete the required fields first" : "Download resume";
    });
    for (const [key, title] of problems) {
      const b = el("button", "", title);
      b.onclick = () => {
        const section = rules.fields[key] ? key : "personal";
        const index = model.sections.findIndex((s) => s.kind === section);
        if (index < 0) return;
        expanded.add(index);
        render();
        const panel = $("sections").children[index];
        const inputs = [...panel.querySelectorAll('[data-key="' + key + '"]')];
        const target = inputs.find((input) => !input.value.trim()) || inputs[0];
        panel.scrollIntoView({ block: "start" });
        if (target) target.focus({ preventScroll: false });
      };
      $("missing").append(b);
    }
  }
  function profiles(row, prefix) {
    const area = el("div", "profile-fields");
    const intro = el("div", "linkheading", "Portfolio or profile links");
    intro.append(star());
    area.append(intro, el("small", "", "Add at least one link. Choose Custom for another site."));
    const links = row.links;
    links.forEach((entry, j) => {
      const part = el("div", "linkrow");
      const select = el("select");
      select.setAttribute("aria-label", "Platform " + (j + 1));
      select.name = prefix + "." + j + ".platform";
      for (const platform of Object.keys(rules.platforms)) {
        select.add(new Option(platform, platform, false, platform === entry.platform));
      }
      select.onchange = () =>
        change(() => {
          entry.platform = select.value;
        });
      const input = inputField(
        "",
        "url",
        rules.platforms[entry.platform],
        "text",
        600,
        entry,
        prefix + "." + j + ".url",
      ).lastElementChild;
      input.setAttribute("aria-label", entry.platform + " URL " + (j + 1));
      input.inputMode = "url";
      input.dataset.key = "links";
      input.required = links.length === 1;
      input.spellcheck = false;
      const remove = button(
        "Remove link " + (j + 1),
        "x",
        () => change(() => links.splice(j, 1)),
        "plain danger",
      );
      remove.disabled = links.length === 1;
      part.append(select, input, remove);
      if (entry.platform === "Custom") {
        const label = inputField(
          "",
          "label",
          "Custom label, e.g. CodeChef",
          "text",
          45,
          entry,
          prefix + "." + j + ".label",
        ).lastElementChild;
        label.className = "linklabel";
        label.setAttribute("aria-label", "Custom label " + (j + 1));
        part.append(label);
      }
      area.append(part);
    });
    if (links.length < rules.maxLinks) {
      area.append(
        button(
          "Add profile link",
          "plus",
          () =>
            change(() => {
              const next = ["LinkedIn", "GitHub", "Instagram", "Portfolio"].find(
                (name) => !links.some((l) => l.platform === name),
              );
              links.push({ platform: next || "Custom", label: "", url: "" });
            }),
          "textlink",
          "Add profile link",
        ),
      );
    }
    return area;
  }
  function render() {
    const list = $("sections"),
      choices = $("choices");
    list.replaceChildren();
    choices.replaceChildren();
    $("template").value = model.template;
    const sections = model.sections;
    sections.forEach((s, i) => {
      const [label, singular, symbol, fields] = schema[s.kind];
      const wrapper = el("section", "section card");
      const header = el("div", "row");
      const toggle = button(
        "Toggle " + label,
        symbol,
        () => {
          if (expanded.has(i)) expanded.delete(i);
          else expanded.add(i);
          body.hidden = !expanded.has(i);
          toggle.setAttribute("aria-expanded", !body.hidden);
        },
        "plain grow",
        s.label || label,
      );
      toggle.setAttribute("aria-expanded", expanded.has(i));
      const required = rules.core.includes(s.kind);
      if (required) toggle.append(star());
      toggle.append(icon("chevron-down"));
      const move = (delta) =>
        change(() => {
          const j = i + delta;
          [sections[i], sections[j]] = [sections[j], sections[i]];
          expanded = new Set([j]);
        });
      const up = button("Move " + label + " up", "arrow-up", () => move(-1));
      const down = button("Move " + label + " down", "arrow-down", () => move(1));
      up.disabled = i === 0;
      down.disabled = i === sections.length - 1;
      header.append(toggle, up, down);
      if (!required)
        header.append(
          button(
            "Delete " + label,
            "trash-2",
            () => {
              if (confirm("Remove " + label + " and its entries? You can undo this."))
                change(() => sections.splice(i, 1));
            },
            "plain danger",
          ),
        );
      const body = el("div", "stack sectionbody");
      body.hidden = !expanded.has(i);
      if (s.kind === "custom") {
        const title = inputField(
          "Section heading",
          "label",
          "Section name",
          "text",
          80,
          s,
          i + ".label",
        );
        title.lastElementChild.addEventListener("input", () => {
          toggle.childNodes[1].nodeValue = s.label || label;
        });
        body.append(title);
      }
      s.rows.forEach((row, j) => {
        const group = el("div", "stack entrybox");
        if (s.kind !== "personal") {
          const top = el("div", "row between");
          top.append(el("small", "", singular + " " + (j + 1)));
          if (!required || s.rows.length > 1)
            top.append(
              button("Remove " + singular + " " + (j + 1), "x", () => change(() => s.rows.splice(j, 1))),
            );
          group.append(top);
        }
        const grid = el("div", s.kind === "personal" ? "fieldgrid" : "stack");
        fields.forEach(([key, label, ph, type, max]) => {
          const name = [i, s.kind, j, key].join(".");
          if (type === "profiles") {
            grid.append(profiles(row, name));
            return;
          }
          const field = inputField(label, key, ph, type, max, row, name);
          if (s.kind === "personal" || key === rules.fields[s.kind]) {
            const text = el("span", "", label);
            text.append(star());
            field.firstChild.replaceWith(text);
            field.lastElementChild.required = true;
            field.lastElementChild.dataset.key = s.kind === "personal" ? key : s.kind;
          }
          if (s.kind === "personal" && key === "location") field.style.gridColumn = "1 / -1";
          grid.append(field);
        });
        group.append(grid);
        body.append(group);
      });
      if (s.rows.length < (s.kind === "personal" ? 1 : Number(editor.dataset.limit))) {
        body.append(
          button(
            "Add " + singular,
            "plus",
            () => change(() => s.rows.push({})),
            "textlink",
            "Add " + singular,
          ),
        );
      }
      wrapper.append(header, body);
      list.append(wrapper);
    });
    for (const [kind, [name, , symbol]] of Object.entries(schema)) {
      if (kind !== "custom" && sections.some((s) => s.kind === kind)) continue;
      const b = button(
        "Add " + name,
        symbol,
        () => {
          $("add-section").close();
          change(() => {
            expanded = new Set([sections.length]);
            sections.push({ kind, label: name, rows: [{}] });
          });
          list.lastElementChild.scrollIntoView({ block: "center" });
        },
        "secondary",
        name,
      );
      b.disabled = sections.length >= 22;
      choices.append(b);
    }
    controls();
  }
  $("undo").onclick = () => historyChange(undo, redo);
  $("redo").onclick = () => historyChange(redo, undo);
  $("template").onchange = (e) =>
    change(() => {
      model.template = e.target.value;
    });
  $("retry").onclick = save;
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && ["z", "y"].includes(e.key.toLowerCase())) {
      e.preventDefault();
      (e.shiftKey || e.key.toLowerCase() === "y" ? $("redo") : $("undo")).click();
    }
  });
  document.addEventListener("click", async (e) => {
    const link = e.target.closest("a[href]");
    if (!link || link.target === "_blank" || (!inflight && saved === JSON.stringify(model))) return;
    e.preventDefault();
    if ((await save()) && link.hasAttribute("href")) location.href = link.href;
  });
  window.addEventListener("beforeunload", (e) => {
    if (inflight || saved !== JSON.stringify(model)) {
      e.preventDefault();
      e.returnValue = "";
    }
  });
  render();
  checklist(rules.missing);
})();
