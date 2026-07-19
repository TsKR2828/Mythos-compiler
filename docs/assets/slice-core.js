(function (root) {
  "use strict";

  const MODE_CLAIM = {
    attested: "earliest_attestation",
    extant: "tradition_active"
  };

  function claims(entry, kind) {
    const values = entry.temporal && Array.isArray(entry.temporal.claims)
      ? entry.temporal.claims
      : [];
    return values.filter((claim) => claim && claim.claim_kind === kind);
  }

  function matches(entry, year, mode) {
    const required = MODE_CLAIM[mode];
    if (!required) throw new Error(`unknown slice mode: ${mode}`);
    const relevant = claims(entry, required);
    if (mode === "attested") {
      return relevant.some((claim) => claim.interval
        && Number.isInteger(claim.interval.end)
        && claim.interval.end <= year);
    }
    return relevant.some((claim) => claim.interval
      && Number.isInteger(claim.interval.start)
      && Number.isInteger(claim.interval.end)
      && claim.interval.start <= year
      && year <= claim.interval.end);
  }

  function evaluate(entries, year, mode) {
    if (!Number.isInteger(year)) throw new Error("slice year must be an integer");
    const required = MODE_CLAIM[mode];
    if (!required) throw new Error(`unknown slice mode: ${mode}`);
    const included = [];
    const excluded = [];
    for (const entry of entries) {
      if (matches(entry, year, mode)) {
        included.push(entry.entry_id);
      } else {
        excluded.push({
          entry_id: entry.entry_id,
          culture_area: entry.culture_area,
          reason: claims(entry, required).length ? "interval_unsatisfied" : "missing_claim",
          required_claim: required
        });
      }
    }
    included.sort();
    excluded.sort((left, right) => String(left.entry_id).localeCompare(String(right.entry_id)));
    return {
      year,
      mode,
      required_claim: required,
      included,
      excluded,
      coverage: {
        total_entries: entries.length,
        included_entries: included.length,
        excluded_entries: excluded.length,
        missing_claim: excluded.filter((item) => item.reason === "missing_claim").length,
        interval_unsatisfied: excluded.filter((item) => item.reason === "interval_unsatisfied").length
      }
    };
  }

  root.MYTHOS_SLICE_CORE = { claims, evaluate, matches };
})(typeof window === "undefined" ? globalThis : window);
