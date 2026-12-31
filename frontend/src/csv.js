// CSV of a table as it appears on screen.
const plain = (v) => typeof v === "string" || typeof v === "number";

function cell(column, row) {
  const raw = row[column.key];
  const shown = column.format ? column.format(raw, row) : raw;   // a link or badge falls back to the raw value
  let text = String(plain(shown) ? shown : raw ?? "");
  // stop spreadsheets running text as a formula
  if (/^([=@\t\r]|[+-](?![\d.₹]))/.test(text)) text = `'${text}`;
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function toCsv(columns, rows) {
  const head = columns.map((c) => cell({ key: "label" }, c));
  return [head, ...rows.map((row) => columns.map((c) => cell(c, row)))].map((line) => line.join(",")).join("\r\n");
}

export function downloadCsv(name, columns, rows) {
  // the BOM makes Excel read the rupee sign correctly
  const url = URL.createObjectURL(new Blob(["\ufeff" + toCsv(columns, rows)], { type: "text/csv" }));
  const link = Object.assign(document.createElement("a"), { href: url, download: `${name}.csv` });
  link.click();
  URL.revokeObjectURL(url);
}
