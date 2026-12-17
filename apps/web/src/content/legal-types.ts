export type LegalBlock =
  | { type: "heading"; level: 2 | 3; text: string }
  | { type: "paragraph"; text: string }
  | { type: "list"; items: string[] }
  | { type: "externalLinks"; items: { label: string; href: string }[] };

export type LegalDocumentContent = {
  title: string;
  blocks: LegalBlock[];
};
