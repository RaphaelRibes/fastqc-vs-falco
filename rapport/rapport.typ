// =============================================================================
// Rapport de Benchmark: FastQC vs Falco
// =============================================================================

#set document(
  title: "Benchmark Comparatif : FastQC vs Falco",
  author: "Raphaël Ribes",
  date: auto,
)

#set page(
  paper: "a4",
  margin: (x: 2.5cm, y: 2.5cm),
  header: context {
    if counter(page).get().first() > 1 [
      #text(size: 9pt, fill: gray)[Stage M2 — Benchmark FastQC vs Falco #h(1fr) Raphaël Ribes]
      #line(length: 100%, stroke: 0.5pt + gray)
    ]
  },
  footer: context {
    let page-num = counter(page).get().first()
    align(center)[#text(size: 9pt)[#page-num]]
  },
)

#set text(size: 11pt, lang: "fr")
#set heading(numbering: "1.1")
#set par(justify: true)

// Style des liens
#show link: it => text(fill: blue, it)

// =============================================================================
// Page de titre
// =============================================================================

#align(center)[
  #v(3cm)
  #text(size: 24pt, weight: "bold")[Benchmark Comparatif]
  #v(0.5cm)
  #text(size: 20pt, weight: "bold")[FastQC vs Falco]
  #v(1cm)
  #text(size: 14pt)[Analyse des performances de contrôle qualité FASTQ\ sur données de datasets]
  #v(2cm)
  #text(size: 12pt)[*Raphaël Ribes*\ Stage M2 Bioinformatique]
  #v(1cm)
  #text(size: 11pt, fill: gray)[#datetime.today().display("[day] [month repr:long] [year]")]
  #v(3cm)
]

// =============================================================================
// Résumé
// =============================================================================
#v(1fr)
#rect(fill: luma(245), inset: 1em, width: 100%)[
  *Résumé* — Ce rapport présente une analyse comparative des performances de deux outils de contrôle qualité pour séquences FASTQ : *FastQC* (implémentation Java de référence) et *Falco* (réimplémentation C++). L'étude porte sur des données métagénomique de datasets, avec une méthodologie basée sur un échantillonnage par déciles et une exécution parallélisée sur cluster HPC via Snakemake. À compléter...
]

#pagebreak()
// =============================================================================
// Table des matières
// =============================================================================

#outline(
  title: [Table des matières],
  indent: auto,
  depth: 2,
)

#pagebreak()

// =============================================================================
// Introduction
// =============================================================================
= Introduction