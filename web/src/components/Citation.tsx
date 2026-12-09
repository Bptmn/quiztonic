import type { Citation } from "../api/types";
import { letter, listText, whereText } from "../lib/format";

export function CitationBox({ citation, lang }: { citation: Citation; lang: string }) {
  const supports = citation.supports_options;
  const where = whereText(citation);
  return (
    <section className="cite">
      <div className="cite-head">
        <h3>{where ? `From your document, ${where.charAt(0).toLowerCase()}${where.slice(1)}` : "From your document"}</h3>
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
