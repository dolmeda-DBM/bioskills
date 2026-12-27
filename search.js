// Offline retrieval. Keep scoring in sync with bioskills.py and tests/search_cases.json.
(() => {
  "use strict";

  function words(text) {
    return text.toLowerCase().replace(/ß/g, "ss").normalize("NFKD")
      .replace(/\p{M}/gu, "").match(/[a-z0-9]+/g) || [];
  }

  function tokenizer(terms) {
    const aliases = new Map();
    const ignored = new Set(terms.ignore);
    let longest = 1;
    for (const [equivalent, phrases] of Object.entries(terms.aliases)) {
      for (const phrase of phrases) {
        const parts = words(phrase);
        const key = parts.join(" ");
        if (!key || aliases.has(key)) throw new Error("Invalid or repeated alias: " + phrase);
        aliases.set(key, equivalent.split(" "));
        longest = Math.max(longest, parts.length);
      }
    }
    return text => {
      const raw = words(text);
      const result = [];
      for (let i = 0; i < raw.length;) {
        let n = Math.min(longest, raw.length - i);
        for (; n > 0; n--) {
          const mapped = aliases.get(raw.slice(i, i + n).join(" "));
          if (mapped) {
            result.push(...mapped);
            i += n;
            break;
          }
        }
        if (!n) {
          if (!ignored.has(raw[i])) result.push(raw[i]);
          i++;
        }
      }
      return result;
    };
  }

  function* fields(row, labels) {
    yield [18, row.name];
    for (const field of ["keywords", "software"]) {
      for (const value of row[field] || []) yield [14, value];
    }
    yield [10, row.description];
    for (const field of ["inputs", "outputs"]) {
      for (const value of row[field] || []) yield [7, value];
    }
    for (const field of ["requirements", "execution"]) {
      for (const value of row[field] || []) yield [4, value];
    }
    if (row.license) yield [4, row.license];
    for (const slug of row.categories || []) {
      yield [3, slug];
      yield [3, labels[slug] || ""];
    }
    for (const tag of [...row.areas, ...row.kinds]) yield [2, tag];
  }

  // The page keeps the catalogue and vocabulary immutable. Cache per entry
  // so filtering or changing the query doesn't re-tokenize every description.
  const cache = new WeakMap();
  function index(row, labels, terms, tokens) {
    const previous = cache.get(row);
    if (previous && previous.labels === labels && previous.terms === terms) return previous;
    const weights = new Map();
    const phrases = [];
    for (const [weight, text] of fields(row, labels)) {
      const parts = tokens(text);
      for (const part of parts) {
        weights.set(part, Math.max(weight, weights.get(part) || 0));
      }
      if (parts.length > 1) phrases.push([weight, " " + parts.join(" ") + " "]);
    }
    const record = {labels, terms, weights, phrases, name: tokens(row.name),
                    opening: tokens(row.description).slice(0, 9)};
    cache.set(row, record);
    return record;
  }

  function rank(entries, query, labels, sources, terms) {
    const tokens = tokenizer(terms);
    const parts = tokens(query);
    const phrase = " " + parts.join(" ") + " ";
    const wanted = [...new Set(parts)];
    const nonOptional = wanted.filter(word => !terms.optional.includes(word));
    const required = nonOptional.length ? nonOptional : wanted;
    const literal = words(query).join(" ");
    const byId = (a, b) => a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
    if (!query.trim()) return [...entries].sort(byId);
    if (!literal) return [];

    function score(row) {
      if (literal === words(row.id).join(" ") || literal === words(row.name).join(" ")) return 10000;
      if (!required.length) return 0;
      const {weights, phrases, name, opening} = index(row, labels, terms, tokens);
      if (!required.every(word => weights.has(word))) {
        const sourceHit = literal === words(row.source).join(" ") ||
                          literal === words(sources[row.source].label).join(" ");
        return sourceHit ? 1 : 0;
      }
      let bonus = name.length > 1 && name.every(word => wanted.includes(word)) ? 18 : 0;
      if (wanted.length > 1) {
        for (const [weight, text] of phrases) {
          if (text.includes(phrase)) bonus = Math.max(bonus, weight);
          else if (wanted.every(word => text.includes(" " + word + " "))) {
            bonus = Math.max(bonus, Math.floor(weight / 2));
          }
        }
        if (wanted.every(word => opening.includes(word))) {
          bonus += 9 - Math.max(...wanted.map(word => opening.indexOf(word)));
        }
      }
      return wanted.reduce((total, word) => total + (weights.get(word) || 0), bonus);
    }

    return entries.map(row => ({row, points: score(row)}))
      .filter(hit => hit.points)
      .sort((a, b) => b.points - a.points || byId(a.row, b.row))
      .map(hit => hit.row);
  }

  // Array sorting is stable, so ties keep the relevance order. Unknown counts go last.
  function byStars(rows, stars) {
    const count = row => stars[row.source] ?? -1;
    return [...rows].sort((a, b) => count(b) - count(a));
  }

  globalThis.BioSkillsSearch = Object.freeze({rank, byStars});
})();
