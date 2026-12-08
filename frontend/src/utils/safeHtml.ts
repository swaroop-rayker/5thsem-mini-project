/**
 * Client-side allow-list sanitiser for third-party summary HTML (MedlinePlus).
 * The backend already sanitises with the same allow-list; this is defence in depth.
 */
const ALLOWED = new Set(['P', 'UL', 'OL', 'LI', 'STRONG', 'EM', 'B', 'I', 'BR']);

function cleanNode(node: Node, doc: Document): Node | null {
  if (node.nodeType === Node.TEXT_NODE) return doc.createTextNode(node.textContent ?? '');
  if (node.nodeType !== Node.ELEMENT_NODE) return null;

  const el = node as Element;
  if (['SCRIPT', 'STYLE', 'IFRAME', 'OBJECT', 'EMBED', 'TEMPLATE'].includes(el.tagName)) return null;

  const children = Array.from(el.childNodes)
    .map((child) => cleanNode(child, doc))
    .filter((n): n is Node => n !== null);

  if (!ALLOWED.has(el.tagName)) {
    const fragment = doc.createDocumentFragment();
    children.forEach((c) => fragment.appendChild(c));
    return fragment;
  }
  const clean = doc.createElement(el.tagName.toLowerCase()); // no attributes copied
  children.forEach((c) => clean.appendChild(c));
  return clean;
}

export function sanitizeSummaryHtml(html: string): string {
  const parsed = new DOMParser().parseFromString(html, 'text/html');
  const out = document.createElement('div');
  Array.from(parsed.body.childNodes).forEach((child) => {
    const cleaned = cleanNode(child, document);
    if (cleaned) out.appendChild(cleaned);
  });
  return out.innerHTML;
}
