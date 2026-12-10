import type { Citation } from "../api/types";
import { letter, listText, whereText } from "../lib/format";

/** `from` names the source: "your document", or "the article" on the demo's Wikipedia quizzes. */
export function CitationBox({ citation, lang, from = "your document" }: { citation: Citation; lang: string; from?: string }) {
  const supports = citation.supports_options;
  const where = whereText(citation);
  return (
    <section className="cite">
      <div className="cite-head">
        <h3>{where ? `From ${from}, ${where.charAt(0).toLowerCase()}${where.slice(1)}` : `From ${from}`}</h3>
        <span className="cite-proves">
          {supports.length ? `Proves ${listText(supports.map(letter))}` : ""}
          {citation.url ? (
            <>
              {supports.length ? ", " : ""}
              <a href={citation.url} target="_blank" rel="noopener noreferrer">
                open the page
              </a>
            </>
          ) : null}
        </span>
      </div>
      <blockquote lang={lang}>
        « <mark>{citation.quote}</mark> »
      </blockquote>
    </section>
  );
}
