// Edit this record for each drop.
#let drop = (
  name: "DROP TITLE",
  catalog: "NG-000",
  lot: "000",
  garment: "TEE",
  material: "Enter fabric and composition",
  weight: "Enter GSM",
  fit: "Enter fit and measurements",
  colorway: "Enter colorway",
  sizes: "Enter size run",
  release: "Enter release date",
)

#let ground = rgb("#0A0A0A")
#let key = rgb("#FF0000")
#let rule = rgb("#2B2B2B")
#let bone = rgb("#E8E8E8")
#let body = ("Helvetica Neue", "Noto Sans KR", "Arial", "DejaVu Sans Mono",)
#let display = ("Bank Gothic", "Archivo Black", "Arial Black", "DejaVu Sans Mono",)
#let mono = ("IBM Plex Mono", "Courier", "DejaVu Sans Mono",)

#set page(paper: "a4", margin: 18mm, fill: ground)
#set text(font: body, size: 10pt, fill: bone)
#set par(leading: 0.7em)
#grid(
  columns: (1fr, auto),
  text(font: mono, tracking: 1pt, "c/o NOGEAR, SEOUL"),
  text(font: mono, "DROP SPEC"),
)
#v(11mm)
#text(font: display, weight: 900, size: 46pt, drop.name)
#v(2mm)
#text(font: mono, weight: 700, fill: key, "FXXK FAKES. STAY NATURAL.")
#v(6mm)
#line(length: 100%, stroke: 1.5pt + key)
#v(5mm)
#table(
  columns: (33%, 1fr),
  inset: 10pt,
  stroke: 0.75pt + rule,
  table.header([*FIELD*], [*SPECIFICATION*]),
  [CAT.NO], drop.catalog,
  [LOT], drop.lot,
  [GARMENT], drop.garment,
  [MATERIAL], drop.material,
  [GSM], drop.weight,
  [FIT], drop.fit,
  [COLORWAY], drop.colorway,
  [SIZE RUN], drop.sizes,
  [RELEASE], drop.release,
)
