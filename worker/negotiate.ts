/**
 * RFC 9110 §12.5.1 `Accept` negotiation.
 *
 * The site serves two representations of its content pages — the rendered HTML
 * and a Markdown twin — from one canonical URL, per the convention documented
 * at https://acceptmarkdown.com/. Getting that right is more than a substring
 * test for "text/markdown": a browser sends
 * `text/html,application/xhtml+xml,application/xml;q=0.9,*​/*;q=0.8`, which
 * contains no Markdown at all yet must not be answered with Markdown, and an
 * agent sending `text/html;q=0, *​/*` has explicitly refused HTML while
 * appearing to accept everything.
 *
 * Two rules do the work, and both matter:
 *
 * - **Specificity beats quality.** A media type's quality is taken from the
 *   *most specific* entry that matches it — `text/markdown` over `text/*` over
 *   `*​/*` — regardless of the q-values on the less specific ones. Without this,
 *   `text/html;q=0, *​/*;q=1` would serve HTML through the wildcard even though
 *   the client just said it does not want HTML.
 * - **Quality then client order.** Among the types that survive, the highest q
 *   wins; a tie is broken by the order the client listed them in, and only then
 *   by the server's own preference.
 */

export interface AcceptEntry {
  type: string;
  subtype: string;
  /** Quality, 0 to 1. An entry at q=0 is a refusal, not a weak preference. */
  q: number;
  /** 3 for `type/subtype`, 2 for `type/*`, 1 for `*​/*`. */
  specificity: number;
  /** Position in the header, so an exact q tie falls back to what was asked first. */
  order: number;
}

/** Parses an `Accept` header into its entries, worst-case tolerant of junk. */
export function parseAccept(header: string | null | undefined): AcceptEntry[] {
  if (!header) return [];

  const entries: AcceptEntry[] = [];
  for (const [order, part] of header.split(",").entries()) {
    const [range, ...parameters] = part.split(";");
    const trimmed = (range ?? "").trim().toLowerCase();
    if (!trimmed) continue;

    const [type, subtype] = trimmed.split("/");
    if (!type || !subtype) continue;

    entries.push({
      type,
      subtype,
      q: quality(parameters),
      specificity: type === "*" ? 1 : subtype === "*" ? 2 : 3,
      order,
    });
  }
  return entries;
}

/**
 * A malformed or out-of-range q is treated as 1 rather than as a refusal: the
 * failure mode of guessing "they want it" is a wrong representation, and of
 * guessing "they refuse it" is a 406 for a client that asked for nothing odd.
 */
function quality(parameters: string[]): number {
  for (const parameter of parameters) {
    const [name, value] = parameter.split("=");
    if (name?.trim().toLowerCase() !== "q") continue;
    const parsed = Number.parseFloat(value ?? "");
    if (!Number.isFinite(parsed)) return 1;
    return Math.min(1, Math.max(0, parsed));
  }
  return 1;
}

/** The quality this header assigns to one media type, by the specificity rule. */
export function qualityFor(entries: AcceptEntry[], mediaType: string): AcceptEntry | null {
  const [type, subtype] = mediaType.toLowerCase().split("/");

  let best: AcceptEntry | null = null;
  for (const entry of entries) {
    const matches =
      (entry.type === "*" && entry.subtype === "*") ||
      (entry.type === type && entry.subtype === "*") ||
      (entry.type === type && entry.subtype === subtype);
    if (!matches) continue;
    // Strictly greater, so the first entry at a given specificity wins and the
    // client's own ordering survives into the tie-break below.
    if (!best || entry.specificity > best.specificity) best = entry;
  }
  return best;
}

/**
 * Picks the representation to serve.
 *
 * `available` is in server-preference order, so its first entry is what a
 * client that expressed no preference gets. Returns `null` when the client has
 * ruled out everything on offer, which is the one case that earns a 406.
 */
export function selectMediaType(
  header: string | null | undefined,
  available: readonly string[],
): string | null {
  const first = available[0];
  if (first === undefined) return null;

  const entries = parseAccept(header);
  // No Accept header at all means no preference, not "nothing is acceptable".
  if (entries.length === 0) return first;

  const candidates = available
    .map((mediaType, preference) => ({
      mediaType,
      preference,
      match: qualityFor(entries, mediaType),
    }))
    .filter((candidate) => candidate.match !== null && candidate.match.q > 0);

  if (candidates.length === 0) return null;

  candidates.sort((a, b) => {
    const quality = (b.match?.q ?? 0) - (a.match?.q ?? 0);
    if (quality !== 0) return quality;
    const stated = (a.match?.order ?? 0) - (b.match?.order ?? 0);
    if (stated !== 0) return stated;
    return a.preference - b.preference;
  });

  return candidates[0]?.mediaType ?? null;
}
