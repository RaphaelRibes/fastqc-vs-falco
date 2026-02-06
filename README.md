# Semaine 1: 02/02/2026-06/02/2026
J'ai commencé jeudi parceque les MOD lundi et mardi puis j'étais malade donc j'ai récupéré mercredi


data : scratch_DATA/data/
 - fastq1: ls -1 scratch_DATA/data/fastq1/E*.fastq.gz | wc -l = 260. Tho E409 existe donc il en manque un paquet ?
 - fastq2: ls -1 scratch_DATA/data/fastq2/E*.fastq.gz | wc -l = 776. Tho E418 existe, sachant R1 R2 on attend 836
 - fastq3: ls -1 scratch_DATA/data/fastq3/E*.fastq.gz | wc -l = 388. Tho E418 existe il en manque une chiée

Ils sont passé où ?


`srun -p cpu-dedicated -A dedicated-cpu@cirad -t 01:00:00 --mem 12G -c 8 --pty bash `

Tests:
- `pixi run fastqc ~/scratch/DATA/data/fastq3/E41_R*.gz -o test_output_fastqc/ -t 6 --memory 10000`
- `pixi run falco ~/scratch/DATA/data/fastq3/E41_R*.gz -o test_output_falco/ -t 6`

On va faire des benchs, je check la taille avec `du -sh ~/scratch/DATA/data/fastq3/E*.fastq.gz | sort -h`
Je m'emmerde pas je récupère tout pour chopper une distribution `du -sh ~/scratch/DATA/data/fastq3/E*.fastq.gz | sort -h | cut -f1 > size.txt`
J'ai automatiser le bouzing dans [un script python](scripts/plotit.py) `pixi run plot_all`
![plot](plots/size_distribution_comparison.png)

Pour les benchs, je vais prendre un fichier par quartile, celui qui sera le plus au centre de ce dernier.
Je penses pas que y'ai besoin de lancer sur les 3 dossier mais c'est pas du variant calling et ça peux pas bouffer plus de 10Go de RAM et 6 coeur donc c'est fine.

But du bench:
- voir %tage de RAM et CPU utilisé
- voir le temps d'execution
- comparer les résultats

Ces derniers sont sensé être les même. On à les `fastqc_data.txt` pour fastqc et falco donc on pourra juste `diff` les deux pour voir les différences. Je m'attends à ce que ce soit identique mais on verra bien.
Y'a des options par défaut aussi dans `falco` je vais mettre les mêmes à fastqc. Y'a que `--extract` a rajouter pour fastqc en fait.

Pixi permet pas de paralleliser donc forcer d'utiliser snakemake (c'était ma consigne dans tout les cas). Je reprend l'architecture de pipeline de [FAHR](https://gitlab.etu.umontpellier.fr/rribes-m1-internship/fahr.git) que j'ai fait pour mon stage de M1.
Par contre je vais faire des tasks pixi pour chaque étape ça sera plus simple.

## En gros
1. Chopper les distribution de taille pour chaque dossier et output 10 paths (1 pour chaque 10%)
2. Lancer les benchs sur ces 10 fichiers pour chaque dossier pour les deux outils: on récupère les sortie des outils ainsi que les identifiants de job pour chopper les stats de RAM et CPU
3. Comparer les résultats des outils et les stats de RAM et CPU avec `seff`
4. Faire un rapport de tout ça

Simple, ça va etre long et relou je pense...

### Distrib des déciles
- `du /scratch/projects/DATA/data/fastq3/E{{ folder }}.gz > size{{ folder }}.tsv` facile ça
- script python qui sort un `.tsv` avec `size | path` et qui sort le fichier avec la taille médiane du décile.

### Bench
#### FastQC
- on garde un `-o fastqc_{{ folder }}_{{ sample }}`
- faut buien préciser `--extract` comme ça c'est en accord avec falco
- on peut mettre `--memory 10000` les threads servant uniquement pour la lecture de plusieurs fichier et on s'en fou

#### Falco
- on garde un `-o falco_{{ folder }}_{{ sample }}`
- le reste est... un peu bizarre, je préfère pas y toucher
- on peut pas mettre `--memory`

#### Récupération des stats
Étant donné qu'on envoit des sbatch, on peu juste préciser le numéro de job dans le fichier de log et basta.
Il faut récupérer chaque numéro de job, faire un seff, et l'attribuer au bon fichier d'entrée.
Je vais ne premier a coup de `grep` et `>` faire un tsv pour l'envoyer dans la prochaine étape.

### Comparaison des résultats
- on peut faire un `diff` des `fastqc_data.txt` pour voir les différences
- on peut faire un plot pour les stats de RAM et CPU

Potit script python pour ça, je vais pas me prendre la tête.

## Implémentation
En fait je peux tout faire dans un script python, même la taille je peux itérer sur les fichiers et faire un `os.path.getsize(filepath)` pour chopper la taille, pas besoin de faire du `du` et du `sort` et tout ça.
Du coup j'ai fait [getdeciles.py](scripts/getdeciles.py) qui sort un tsv par pop.
Ensuite j'ai fait [dispta.sh](scripts/dispat.sh) pour bah dispatcher les jobs (vu que c'est en shell c'est dispat**sh** oui), j'aurai plus a copier les codes en script et les caller dans snakemake plus tard pour complètement paralléliser les étapes.
Enfin j'ai fait [benchresults.py](scripts/benchresults.py) pour récupérer les stats de RAM, CPU et temps à partir des logs de slurm et faire les comparaisons entre les outils.
Alors ça prend un temps de fou parce que seff est super lent, ça sera parallélisé plein balle en snakemake donc pas un problème.

## Résultats préliminaire
### Pop1
![pop1](plots/resource_usage_pop_1.png)
### Pop2
![pop2](plots/resource_usage_pop_2.png)
### Pop3
![pop3](plots/resource_usage_pop_3.png)

Du coup la moyenne de x3 en temps d'après le papier bah ptdr c'est pas vrai. J'ai pas encore fait les tests entre les fichiers de sortie tho.
Aller maintenant pipeline.