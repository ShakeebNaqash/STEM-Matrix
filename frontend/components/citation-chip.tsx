import { shortBook } from "@/lib/format";
import type { Citation } from "@/lib/types";

function citationLabel(citation: Citation): string {
  const book = shortBook(citation.book);
  if (citation.page === null) return citation.section ? `${book} · ${citation.section}` : book;
  return `${book} · p. ${citation.page}`;
}

export function CitationChip({
  citation,
  onOpen,
}: {
  citation: Citation;
  onOpen: () => void;
}) {
  return (
    <button
      type="button"
      onClick={(event) => {
        event.stopPropagation();
        onOpen();
      }}
      className="rounded-full bg-textbook-soft px-2.5 py-1 text-left text-xs font-medium text-textbook hover:opacity-80"
    >
      {citationLabel(citation)}
    </button>
  );
}
