/* A static catalogue: no search requests, tracking or client-side storage. */
"use strict";

const $ = selector => document.querySelector(selector);
const pageSize = 12;
const query = $("#query");
const source = $("#source");
const sort = $("#sort");
const filters = $("#filters");
const results = $("#results");
const heading = $("#heading");
const more = $("#more");

function element(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function button(label, action, cls) {
  const node = element("button", label, cls);
  node.type = "button";
  node.addEventListener("click", action);
  return node;
}

function originalLink(url, label) {
  const href = new URL(url);
  if (href.protocol !== "https:" || !["github.com", "clawbio.ai"].includes(href.host)) {
    throw new Error("Unrecognised source");
  }
  const link = element("a", label + " ↗");
  link.href = href.href;
  return link;
}

let messageTimer;
async function copy(value, label) {
  try {
    await navigator.clipboard.writeText(value);
    $("#feedback").textContent = label + " copied";
    clearTimeout(messageTimer);
    messageTimer = setTimeout(() => { $("#feedback").textContent = ""; }, 2200);
  } catch {
    window.prompt("Copy " + label.toLowerCase(), value);
  }
}

function countLabel(rows) {
  const servers = rows.filter(row => row.kinds.includes("mcp-server")).length;
  const skills = rows.length - servers;
  const parts = [];
  if (skills || !servers) parts.push(skills + (skills === 1 ? " skill" : " skills"));
  if (servers) parts.push(servers + (servers === 1 ? " MCP server" : " MCP servers"));
  return parts.join(" · ");
}

function starCount(skill, stars) {
  const count = stars.stars[skill.source];
  return count === undefined ? "Unknown" : count.toLocaleString("en");
}

function card(skill, categories, sources, stars) {
  const item = element("article");
  const title = element("h3", skill.name);
  title.tabIndex = -1;
  const origin = element("div", sources[skill.source].label, "source");
  const badge = element("span", undefined, "stars");
  const icon = element("span", "★ ");
  icon.setAttribute("aria-hidden", "true");
  badge.append(icon, starCount(skill, stars), element("span", " GitHub stars for this repository", "sr"));
  origin.append(badge);
  item.append(title, origin, element("p", skill.description));

  const tags = element("div", undefined, "tags");
  if (skill.kinds.includes("mcp-server")) tags.append(element("span", "MCP server"));
  for (const id of skill.categories) tags.append(element("span", categories[id]));

  const actions = element("div", undefined, "links");
  skill.references.forEach((url, i) => {
    const text = skill.references.length > 1 ? "Link " + (i + 1)
      : url.startsWith("https://github.com/") ? "Repository" : "ClawBio link";
    const link = originalLink(url, text);
    link.setAttribute("aria-label", text + ": " + skill.id);
    actions.append(link);
  });
  const copyId = button("Copy ID", () => copy(skill.id, "Entry ID"));
  copyId.setAttribute("aria-label", "Copy ID: " + skill.id);
  const information = element("dl");
  information.id = "metadata-" + skill.id;
  information.hidden = true;
  const details = button("Details", () => {
    information.hidden = !information.hidden;
    details.setAttribute("aria-expanded", String(!information.hidden));
  }, "toggle");
  details.setAttribute("aria-expanded", "false");
  details.setAttribute("aria-controls", information.id);
  details.setAttribute("aria-label", "Details: " + skill.id);
  const fields = {
    "Entry ID": skill.id,
    Inputs: skill.inputs,
    Outputs: skill.outputs,
    Software: skill.software,
    Requirements: skill.requirements,
    Execution: skill.execution,
    Licence: skill.license,
    Keywords: skill.keywords,
    "Repository stars": starCount(skill, stars) +
      (stars.checked_at ? " (checked " + stars.checked_at.slice(0, 10) + ")" : ""),
    "Source checked": sources[skill.source].checked_at.slice(0, 10)
  };
  for (const [label, value] of Object.entries(fields)) {
    if (!value?.length) continue;
    information.append(element("dt", label),
                       element("dd", Array.isArray(value) ? value.join(", ") : value));
  }
  actions.append(copyId, details, information);
  item.append(tags, actions);
  return item;
}

function configure(catalogue, categories, terms, stars) {
  const { entries, sources } = catalogue;
  const byLabel = ([, a], [, b]) => a.localeCompare(b, "en");
  const byName = (a, b) => a.name.localeCompare(b.name, "en") || a.id.localeCompare(b.id, "en");
  const all = [...entries].sort(byName);
  const categoryBoxes = [];
  let matches = [];
  let shown = 0;
  let delay;

  for (const id of Object.keys(sources).sort((a, b) => sources[a].label.localeCompare(sources[b].label, "en"))) {
    source.add(new Option(sources[id].label, id));
  }
  for (const [key, name] of Object.entries(categories).sort(byLabel)) {
    const count = entries.filter(row => row.categories.includes(key)).length;
    if (!count) continue;
    const label = element("label");
    const box = element("input");
    box.type = "checkbox";
    box.value = key;
    box.setAttribute("aria-label", name);
    label.append(box, name, element("span", count));
    $("#categories").append(label);
    categoryBoxes.push(box);
  }

  function nextPage(moveFocus) {
    const start = shown;
    const batch = matches.slice(start, start + pageSize);
    results.append(...batch.map(row => card(row, categories, sources, stars)));
    shown += batch.length;
    more.hidden = shown >= matches.length;
    if (moveFocus && batch.length) results.children[start].querySelector("h3").focus();
  }

  function clear() {
    query.value = "";
    source.value = "";
    for (const box of categoryBoxes) box.checked = false;
  }

  function render() {
    clearTimeout(delay);
    delay = null;
    const text = query.value.trim();
    const active = categoryBoxes.filter(box => box.checked);
    const selection = $("#selection");
    selection.replaceChildren();

    // Fragments stay in the browser, including on requests for shared searches.
    const params = new URLSearchParams();
    function addFilter(key, value, label, unset) {
      params.append(key, value);
      const chip = button(label + " ×", () => {
        unset();
        render();
        heading.focus();
      }, "chip");
      chip.setAttribute("aria-label", "Remove " + label);
      selection.append(chip);
    }
    if (text) addFilter("q", text, "“" + text + "”", () => { query.value = ""; });
    if (source.value) addFilter("source", source.value, sources[source.value].label,
                                () => { source.value = ""; });
    for (const box of active) {
      addFilter("category", box.value, categories[box.value], () => { box.checked = false; });
    }
    if (selection.childElementCount > 1) {
      selection.append(button("Clear all", () => { clear(); render(); query.focus(); }));
    }
    if (sort.value !== "stars") params.append("sort", sort.value);
    const hash = params.toString();
    history.replaceState(null, "", location.pathname + (hash ? "#" + hash : ""));
    const relevant = text ? BioSkillsSearch.rank(entries, text, categories, sources, terms) : all;
    const ranked = sort.value === "stars" ? BioSkillsSearch.byStars(relevant, stars.stars) : relevant;
    matches = ranked.filter(row =>
      (!source.value || source.value === row.source) &&
      active.every(box => row.categories.includes(box.value))
    );
    heading.textContent = countLabel(matches);
    results.replaceChildren();
    if (!matches.length) {
      const notice = element("p", "Try another term or remove a filter. ", "notice");
      notice.append(button("Show all results", () => { clear(); render(); query.focus(); }));
      results.append(notice);
    }
    shown = 0;
    nextPage(false);
  }

  function restore() {
    clear();
    const params = new URLSearchParams(location.hash.slice(1));
    query.value = (params.get("q") || "").slice(0, query.maxLength);
    const selected = params.get("source");
    if (selected && Object.hasOwn(sources, selected)) source.value = selected;
    sort.value = params.get("sort") === "relevance" ? "relevance" : "stars";
    const tags = new Set(params.getAll("category"));
    for (const box of categoryBoxes) box.checked = tags.has(box.value);
    render();
  }

  filters.open = !matchMedia("(max-width: 800px)").matches;
  $("#metric").textContent = countLabel(entries) + " · " + Object.keys(sources).length + " sources";
  $("#search").addEventListener("submit", event => {
    event.preventDefault();
    render();
    heading.focus();
  });
  query.addEventListener("input", () => {
    clearTimeout(delay);
    delay = setTimeout(render, 180);
  });
  for (const example of document.querySelectorAll(".examples button")) {
    example.addEventListener("click", () => {
      clear();
      query.value = example.textContent;
      render();
      heading.focus();
    });
  }
  filters.addEventListener("change", render);
  sort.addEventListener("change", render);
  if (stars.checked_at) $("#stars-date").textContent = " Updated " + stars.checked_at.slice(0, 10) + ".";
  $("#skip").addEventListener("click", () => heading.focus());
  $("#share").addEventListener("click", () => {
    if (delay) render();
    copy(location.href, "Search link");
  });
  more.addEventListener("click", () => nextPage(true));
  window.addEventListener("hashchange", restore);
  restore();
  for (const selector of ["#search", ".examples", ".layout"]) $(selector).hidden = false;
}

async function loadJSON(file) {
  const response = await fetch(file, { credentials: "omit" });
  if (!response.ok) throw new Error("Missing catalogue data");
  return response.json();
}

async function start() {
  try {
    if (!globalThis.BioSkillsSearch?.byStars) throw new Error("Missing search engine");
    const files = ["catalog.json", "categories.json", "search_terms.json", "stars.json"];
    configure(...await Promise.all(files.map(loadJSON)));
  } catch {
    $("#error").hidden = false;
  }
}
start();
