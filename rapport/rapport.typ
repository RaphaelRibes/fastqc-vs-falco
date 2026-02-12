#import "@preview/oxdraw:0.1.0": *

// =============================================================================
// Rapport de Benchmark: FastQC vs Falco
// =============================================================================

#set document(
  title: "Benchmark Comparatif : `FastQC` vs Falco",
  author: "Raphaël Ribes",
  date: auto,
)

#set page(
  paper: "a4",
  margin: (x: 2.5cm, y: 2.5cm),
  header: context {
    if counter(page).get().first() > 1 [
      #text(size: 9pt, fill: gray)[Stage M2 -- Benchmark `FastQC` vs `Falco` #h(1fr) Raphaël Ribes]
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
  #text(size: 20pt, weight: "bold")[`FastQC` vs `Falco`]
  #v(1cm)
  #text(size: 14pt)[Analyse des performances de contrôle qualité FASTQ]
  #v(2cm)
  #text(size: 12pt)[*Raphaël Ribes*\ M2 Bioinformatique]
  #v(1cm)
  #text(size: 11pt, fill: gray)[#datetime.today().display("[day] [month repr:long] [year]")]
  #v(3cm)
]

// =============================================================================
// Résumé
// =============================================================================
#v(1fr)
#rect(fill: luma(245), inset: 1em, width: 100%)[
  *Résumé* : Ce rapport présente une analyse comparative des performances de deux outils de contrôle qualité pour séquences `FASTQ` : 
  `FastQC` (implémentation Java) et `Falco` (implémentation C++). Cette comparaison porte sur des données métagénomiques réelles. 
  Les résultats confirment un gain de temps substantiel avec `Falco` tout en soulignant des différences, notamment sur l'analyse par tuile.
  Un pipeline conteneurisé et personalisable a été développé pour assurer la reproductibilité de cette expérience sur d'autres datasets.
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

Le contrôle qualité des données de séquençage à haut débit (NGS) est une étape critique pour garantir la fiabilité des analyses en aval. 
`FastQC` s'est imposé comme l'outil standard pour cette tâche, offrant une suite complète de métriques visuelles et quantitatives @FastQC.
Les biologiste l'adore car il est facile à utiliser et fournit des rapports clairs.
Cependant, écrit en Java et souvent exécuté de manière séquentielle, il peut devenir un goulot d'étranglement 
face à l'augmentation massive des volumes de données générés par les séquenceurs modernes.

`Falco` est une réimplémentation en C++ de FastQC, conçue pour être significativement plus performante (jusqu'à 3x plus rapide)
tout en produisant des résultats équivalents @Falco. 

Ce rapport évalue `Falco` par rapport à `FastQC` sur un jeu de données réelles (jeu de données de séquençage), 
en se concentrant sur trois axes principaux :
1.  La *vitesse d'exécution* (Wall time & CPU time).
2.  L'*efficacité mémoire* (Max RSS - Resident Set Size).
3.  L'*efficacité CPU* (CPU Efficiency (%))
4.  La *fidélité des résultats* (concordance fichier par fichier).

L'objectif final est de déterminer si `Falco` peut remplacer `FastQC` dans un pipelines
sans compromettre la qualité des résultats, tout en réduisant l'empreinte carbone et le temps de calcul.

= Matériel et Méthodes

== Données et Échantillonnage

Les données proviennent du projet de séquençage de jeu de données métagénomique et sont organisées en trois populations distinctes : 
`fastq1`, `fastq2`, et `fastq3`. 
Traiter l'intégralité du dataset pour un benchmark serait trop coûteux en temps de calcul.

Pour assurer une représentativité des données avec le moins de biais possible tout en utilisant pas l'entièretée de ces dernières,
j'ai mis en place une stratégie d'échantillonnage par déciles :
1.  Calcul de la distribution de taille de tous les fichiers FASTQ pour chaque population.
2.  Division de chaque population en 10 déciles de taille égale.
3.  Sélection du fichier médian de chaque décile.

Cette méthode garantit que je teste les outils sur toute la gamme de tailles de fichiers disponibles, des plus petits aux plus volumineux (> 10 Go),
permettant d'analyser l'impact de la taille sur les performances.

#figure(
  image("../plots/size_distribution_comparison.png", width: 75%),
  caption: [Distribution des tailles de fichiers pour les trois populations. Les points indiquent les fichiers sélectionnés pour le benchmark.],
)

== Pipeline d'analyse

#oxdraw("
graph LR
    A[generate_deciles] --> B[run_fastqc]
    A --> C[run_falco]
    B --> D[diff_fastqc<br/>falco]
    C --> D
    D --> E[summarize<br/>folder_diffs]
    E --> F[merge_summaries]
")

Le benchmark a été géré `Snakemake` pour la paralélisation et `Pixi` pour les environnements logiciels.
L'exécution a eu lieu sur un cluster HPC via SLURM.

- *Environnement* : Les outils ont été installés dans un environnement isolé via Pixi.
  - `FastQC v0.12.1`
  - `Falco v1.2.1`
- *Comparaison Qualitative* : Un script Python dédié (`diff_fastqc.py`) a comparé les fichiers de sortie bruts (`fastqc_data.txt`) produits par les deux outils. Chaque module (ex: _Per base sequence quality_) est comparé.
- *Mesures de performance* : Les ressources (CPU, RAM, Temps) ont été extraites directement des logs de job SLURM (`sacct`), fournissant des mesures précises de l'utilisation réelle des ressources.
- *Conteneurisation* : Les environements `Pixi` ont ensuit été conteneurisé en image `apptainer` avec `pixitainer` @Pixitainer pour garantir la portabilité et la reproductibilité du benchmark sur d'autres infrastructures.

= Résultats : Performance

#figure(
  image("../plots/global_resource_usage.png", width: 95%),
  caption: [Comparaison globale des ressources de `Falco` (orange) contre `FastQC` (bleu).],
)

== Consommation Mémoire (RAM)

La consommation mémoire maximale (MaxRSS) est également un facteur critique sur les HPCs.
Contrairement à l'attente initiale, la consommation mémoire de `Falco` est légèrement inférieur à celle de FastQC, 
voire égale pour les très gros fichiers.
Les deux outils montrent une utilisation mémoire qui scale linéairement avec la taille du fichier sachant que l'on ne peux pas donner plus de 10Go aux outils.
On remarque aussi des points ne suivant pas cette tendance linéaire, notamment pour les fichiers de taille intermédiaire (entre 1 et 5 Go), 
où `FastQC` peut parfois consommer moins de mémoire que `Falco`.

== Utilisation CPU

Sachant que les deux outils utilisent 1 CPU par fichier, il ne faisait pas de sens de donner 2 CPUs par tâche.
Cependant on remarque que les deux logiciels utilisent pleinement ce thread sauf pour des petits fichiers (< 1 Go) où l'efficacité CPU peut chuter.
En vue du Runtime très faible de ces fichiers, je pense juste qu'il n'a pas eu le temps d'utiliser pleinement le CPU.

== Temps d'exécution (Vitesse)

Les résultats montrent une accélération systématique avec Falco, particulièrement notable sur les fichiers volumineux.
Par exemple, pour le fichier (~10.7 Go), `FastQC` prend environ 803 secondes, tandis que `Falco` termine en 580 secondes, soit un gain de temps de près de 40%.
En revanche on se rend compte que `FastQC` est notablement plus lents pour des fichiers entre 3 et 6Go, ce qui correspond à la taille de la majorité des fichiers du dataset.

= Résultats : Comparaison Qualitative

La comparaison module par module a révélé plusieurs divergences systématiques entre `Falco` et `Falco`. 
Bien que `Falco` vise à être un remplacement facile, des différences existent dans la structure des rapports.

== Modules avec différences notables

L'analyse des fichiers de différences a mis en évidence des écarts récurrents sur certains modules spécifiques :

1.  _Per tile sequence quality_ : C'est la différence la plus marquée. Les dimensions des matrices de données diffèrent souvent. Cela suggère que `Falco` agrège ou rapporte les données par tuile différemment de FastQC, ou qu'il gère différemment les identifiants de tuiles des séquenceurs Illumina récents.
2.  _Adapter Content_ : Des différences de dimension sont également observées ici. Cela peut provenir d'une liste d'adaptateurs par défaut légèrement différente ou d'une méthode de détection des adaptateurs (k-mers) implémentée différemment.
3.  _Basic Statistics_ : Une différence mineure de dimension (souvent 7 lignes vs 6) est notée. `Falco` semble omettre ou ajouter une métrique dans le tableau récapitulatif initial (possiblement le type d'encodage ou le nom de fichier).
4.  _Per sequence GC content_ : Des différences numériques mineures sont observées, probablement dues à des différences d'arrondi ou d'implémentation de l'algorithme de calcul.

== Impact des différences

Il est important de noter que pour les métriques les plus critiques pour un contrôle qualité de routine telle que
_Per base sequence quality_ et _Per sequence quality scores_, les résultats sont très similaires, voire identiques. 
Les différences se concentrent sur des modules plus spécifiques (tuiles, adaptateurs).

= Conclusion

Je confirme que `Falco` est une alternative viable et performante à `FastQC` pour le contrôle qualité.

*Points forts :*
- *Rapidité* : Légèrement plus rapide que `FastQC`, avec un gain de temps significatif sur les gros fichiers.
- *Scalabilité* : Gère efficacement les gros fichiers FASTQ (> 10 Go).
- *Compatibilité* : Produit des rapports visuellement très proches de `Falco`.

*Points d'attention :*
- *Fidélité stricte* : Des différences structurelles existent (Tuiles, Adaptateurs).

#v(1fr)
#bibliography("works.bib")
