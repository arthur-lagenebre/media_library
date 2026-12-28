# media_library

[![Tests](https://github.com/arthur-lagenebre/media_library/actions/workflows/tests.yml/badge.svg)](https://github.com/arthur-lagenebre/media_library/actions/workflows/tests.yml)
[![Python 3.14+](https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![Généré par Claude Code](https://img.shields.io/badge/G%C3%A9n%C3%A9r%C3%A9%20par-Claude%20Code-D97757?logo=claude&logoColor=white)](https://claude.com/claude-code)

Outils personnels pour étiqueter une médiathèque à partir de [TMDB](https://www.themoviedb.org) pour les films et les séries, en français, et de [MusicBrainz](https://musicbrainz.org) pour la musique : les métadonnées sont écrites **directement dans les fichiers** — `.mkv`, `.flac`, `.mp3` — (sans ré-encodage ni remux, c'est quasi instantané), pour que chaque fichier reste autonome. Les livres, BD, comics et mangas portent déjà leur fiche (`ComicInfo.xml`, `.opf`) : ils ne sont pas modifiés.

**media_library est l'atelier** : il nettoie, renomme, convertit et étiquette, mais ne produit **aucune page**. La médiathèque se *lit* depuis [media_hub](../media_hub), le serveur du NAS, qui réutilise les lecteurs de tags de `libraries/` (MKV, FLAC, MP3, CBZ, EPUB) sans rien écrire dans les fichiers.

| Script | Rôle |
| --- | --- |
| [scripts/Video/Movies/Metadata.py](scripts/Video/Movies/Metadata.py) | Étiquette des films : titre, date de sortie **française**, synopsis, casting, genres, jaquette, noms de pistes  |
| [scripts/Video/TV_Shows/Metadata.py](scripts/Video/TV_Shows/Metadata.py) | Idem pour une série, saison par saison, |
| [scripts/Music/Metadata.py](scripts/Music/Metadata.py) | Étiquette des albums `.flac` et `.mp3` depuis MusicBrainz : tags à la Picard, identifiants, pochette ; ReplayGain et paroles restent en place |
| [scripts/Music/Cover.py](scripts/Music/Cover.py) | Embarque dans les pistes le fichier `cover.jpg` / `cover.png` du dossier de chaque album — les pochettes seules, aucun tag touché, sans Internet (image réduite à 1500x1500 et convertie en JPEG au passage, avec `ffmpeg`) ; `--candidates` (avec Internet) dépose dans `_covers/` les pochettes entre lesquelles choisir ; `--best` (avec Internet) écrit seul en `cover.jpg` la meilleure pochette de chaque album qui n'en a pas |
| [scripts/Music/Discography.py](scripts/Music/Discography.py) | Pose dans le dossier de chaque artiste la pochette `1997 - OK Computer.jpg` (ou un fichier vide `1997 - OK Computer` sans pochette) de chaque album qu'il a sorti d'après MusicBrainz et que la médiathèque n'a pas ; les albums possédés ne sont jamais touchés ; `--candidates` dépose dans `_covers/<album>/` toutes les pochettes de toutes les éditions pour choisir la meilleure |
| [scripts/Video/TV_Shows/Rename_Episodes.py](scripts/Video/TV_Shows/Rename_Episodes.py) | Renomme les épisodes en `{numéro} - {titre TMDB}.ext`, sous-titres compris |
| [scripts/Video/Movies/Rename_Movies.py](scripts/Video/Movies/Rename_Movies.py) | Renomme les dossiers de films en `Titre (Année)`, avec épinglage de l'id TMDB |
| [scripts/Music/Rename_Tracks.py](scripts/Music/Rename_Tracks.py) | Renomme les pistes des albums `.flac` et `.mp3` en `{numéro} - {titre MusicBrainz}.flac` (ou `.mp3`), paroles `.lrc` comprises |
| [scripts/Video/Verify_Mkv.py](scripts/Video/Verify_Mkv.py) | Contrôle la structure Matroska des `.mkv` d'un dossier, et remultiplexe ceux qui sont abîmés |
| [scripts/Music/Verify_Flac.py](scripts/Music/Verify_Flac.py) | Contrôle les `.flac` d'un dossier, en lecture seule : fichier coupé, CRC de chaque trame, empreinte MD5 du son |
| [scripts/Music/Verify_Mp3.py](scripts/Music/Verify_Mp3.py) | Contrôle les `.mp3` d'un dossier, en lecture seule : fichier coupé, trou, bruit dans la chaîne de trames, nombre de trames annoncé |
| [scripts/Books/Verify_Epub.py](scripts/Books/Verify_Epub.py) | Contrôle les `.epub` d'un dossier, en lecture seule et sans Java : archive et CRC, `mimetype`, conteneur, `.opf` (manifeste, spine, navigation), XHTML bien formé, liens et ancres, images et ressources CSS citées, type des images, accolades du CSS, fichiers hors manifeste, résidus ; code 1 s'il reste un livre en défaut |
| [scripts/Books/Clean_Epub.py](scripts/Books/Clean_Epub.py) | Nettoie les `.epub` : retire leurs résidus (`__MACOSX`, `.DS_Store`…), répare l'archive (`mimetype`, doublons), assainit la fiche de l'`.opf` ; contrôlé avant de remplacer, original gardé en `.bak` |
| [scripts/Video/Avi_To_Mkv.py](scripts/Video/Avi_To_Mkv.py) | Remultiplexe les `.avi` en `.mkv` sans réencodage, sous-titres adjacents compris |
| [scripts/Video/Mp4_To_Mkv.py](scripts/Video/Mp4_To_Mkv.py) | Idem pour les `.mp4`, en gardant les langues de pistes que le fichier déclare déjà |
| [scripts/Music/Wav_To_Flac.py](scripts/Music/Wav_To_Flac.py) | Encode les `.wav` en `.flac`, sans perte et vérifié : le son décodé des deux fichiers doit avoir la même empreinte |
| [scripts/Music/Flac_To_Mp3.py](scripts/Music/Flac_To_Mp3.py) | Copie MP3 des `.flac` (320 kb/s constant, ou V0 avec `--quality v0`), dans un autre dossier qui reprend la même arborescence : tags, pochette embarquée et `cover.jpg` suivent, chaque `.mp3` est contrôlé, les `.flac` ne sont jamais touchés ; les albums qu'on n'a qu'en `.mp3` sont recopiés tels quels |

Tous les scripts acceptent **`--log FICHIER`** pour garder une trace du passage, et n'écrivent aucun journal sans lui. Les contrôles, les conversions et l'étiquetage (`Metadata.py`) y écrivent leur bilan structuré ; les autres y recopient ce qu'ils affichent, écrit en fin de passage (même après une erreur), sans les lignes de progression.

Les scripts qu'on lance vivent sous [scripts/](scripts/), rangés par domaine comme [libraries/](libraries/) : un dossier par domaine, jamais un dossier par type d'action. Les scripts de musique sont à plat dans `scripts/Music/` ; ceux de vidéo sont à plat dans `scripts/Video/`, sauf l'étiquetage et le renommage, qui existent en deux exemplaires (films, séries) et ont chacun leur sous-dossier. Le reste est interne :

```text
scripts/Video/Movies/   étiquetage et renommage des films
scripts/Video/TV_Shows/ la même chose pour les séries
scripts/Video/          à plat : conversions en .mkv qui précèdent l'étiquetage (Avi_To_Mkv.py, Mp4_To_Mkv.py) et contrôle de la structure des .mkv, avec réparation (Verify_Mkv.py)
scripts/Music/          tout ce qui se lance pour la musique : étiquetage et renommage des albums depuis MusicBrainz, pochettes, albums manquants, conversion des .wav en .flac, contrôle des .flac et des .mp3
scripts/Books/          tout ce qui se lance pour les livres : contrôle et nettoyage des `.epub`
libraries/common/       ce qui ne dépend d'aucun domaine : cache, ligne de commande, bilan d'un passage, noms de fichiers, renommage, GET HTTP avec réessais, disque local ou partage réseau
libraries/video/        tout ce qui touche aux films et aux séries
libraries/music/        tout ce qui touche à la musique
libraries/books/        tout ce qui touche aux livres : lecture des `.cbz` et `.epub`, étagère, contrôle et nettoyage des `.epub`
tests/                  les tests
docs/                   les décisions prises, le renvoi vers la liste des travaux (Notion) et l'usage des agents et des skills Claude Code
.claude/                les agents et les skills du dépôt (ce dossier doit rester à la racine)
```

[libraries/common/](libraries/common/) porte ce qui ne dépend d'aucun domaine : cache disque, ligne de commande, bilan d'un passage, noms de fichiers, renommage sans perte, tri des titres, GET HTTP avec réessais (partagé par TMDB et MusicBrainz), reconnaissance d'un partage réseau (les lectures de `mkvmerge`, `ffprobe` et `mkvextract` y reçoivent un délai de 120 s, pour qu'un NAS qui ne répond plus ne fige pas le passage). [libraries/video/](libraries/video/) porte l'accès TMDB, la lecture/écriture des `.mkv`, l'analyse des noms de fichiers, le chemin commun des conversions en `.mkv` (`Avi_To_Mkv.py` et `Mp4_To_Mkv.py`), les tags visés pour un film ou un épisode, les raisons de douter d'une association, l'association d'un fichier à sa fiche TMDB (et le replacement des films par leur saga) et les fichiers d'un passage de `Movies/Metadata.py` (`metadata.log`, `metadata.ok`, `metadata.collections`). [libraries/music/](libraries/music/) porte l'accès MusicBrainz, la lecture/écriture des `.flac` et des `.mp3`, la reconnaissance des albums, le catalogue et les albums manquants. `video` et `music` ne se connaissent pas : chacun n'emprunte qu'à `common` (un test le vérifie). Aucune dépendance pip : uniquement la bibliothèque standard.

## Prérequis

- Python 3.14 ou plus récent
- [MKVToolNix](https://mkvtoolnix.download) (`mkvpropedit`, `mkvmerge`, `mkvextract`) — obligatoire pour écrire
- [FFmpeg](https://ffmpeg.org) (`ffprobe`) — facultatif : débit audio dans le nom des pistes, détection des fichiers dont la durée ne correspond pas à l'épisode, et contrôle de la durée après conversion d'un `.avi` ou d'un `.mp4` ; **requis** (avec `ffprobe`) pour `Wav_To_Flac.py`, qui encode et compare le son ; **requis** pour `Flac_To_Mp3.py` (avec l'encodeur `libmp3lame`, présent dans la version de `winget`) ; nécessaire à `Cover.py --apply` pour réduire ou convertir une pochette

```powershell
winget install MoritzBunkus.MKVToolNix
winget install Gyan.FFmpeg
```

`Rename_Episodes.py` et `Rename_Tracks.py` n'ont besoin d'aucun de ces outils : ils ne touchent qu'aux noms de fichiers. `Music/Metadata.py` non plus : il lit et écrit les `.flac` et les `.mp3` lui-même, et MusicBrainz ne demande aucune clé.

## Clé TMDB

Copier `.env.example` en `.env` à la racine et y renseigner la clé (themoviedb.org → Paramètres → API). Le `.env` n'est jamais commité, et sert à tous les scripts du dépôt.

```text
TMDB_KEY=votre_cle
```

C'est la **seule** source : ni variable d'environnement, ni constante dans les scripts. Le fichier est cherché en remontant depuis le dossier du script, donc tous s'en servent sans qu'on ait rien à exporter. La clé v3 (hexadécimale) comme le token de lecture v4 (JWT) fonctionnent.

## Utilisation

**Tous les scripts démarrent en simulation** : rien n'est écrit tant que `--apply` n'est pas passé. `--verify` (les `Metadata.py`) compare l'état des fichiers à TMDB sans rien modifier.

### Films

`--dir` est parcouru **récursivement**, aussi profond qu'il y a des dossiers : films à plat, dossiers de saga (`DCEU/01 - Man of Steel.mkv`) et étages intermédiaires (`Batman/Nolan Trilogy/…`) cohabitent. Un **dossier n'est jamais un film** : il ne compte ni ne se traite, il range. Il prête seulement son nom au film qu'il contient quand il n'en contient qu'un — c'est là que vit le titre dans `Inception (2010)/film.mkv`. Partout ailleurs c'est le nom du **fichier** qui parle, et les dossiers au-dessus viennent en **renfort** — du plus proche au plus lointain : `Resident Evil/Animation/3 - Vendetta.mkv` cherche `Vendetta` (qui donne *V pour Vendetta*…), puis `Resident Evil Vendetta`. Le renfort ne l'emporte que si le titre trouvé contient à la fois le dossier et ce qu'on cherchait. À titre égal, TMDB classant par popularité, une fiche portant **exactement** le titre cherché passe devant (`Blade` doit rendre *Blade*, pas *Blade II*).

Un sous-titre dont le **nom** dit « forcé » alors que le drapeau manque se voit poser le drapeau — sinon le renommer d'après ses drapeaux effacerait l'information. Un nom qui le nie (« Non forcé », « Not forced », « pas forcé ») ne pose rien, pas plus que « Forces spéciales » ou « Forcément » ; de même, « Non SDH » ou « sans malentendants » ne pose pas le drapeau malentendant. Et quand une piste reste **ambiguë** (un « forcé » non transposable parce qu'une autre piste porte déjà le drapeau, ou deux pistes de même langue qui porteraient le même nom), le film n'est **pas traité du tout** : rien n'est modifié, la raison s'affiche sous `[NON TRAITE]`, et le bilan les compte.

Une piste audio qui se déclare **audiodescription** (drapeau malvoyant) ou **commentaire** le dit dans son nom — `E-AC-3 5.1 640 kb/s AD`, `AC-3 2.0 Commentary` — et n'est jamais choisie comme piste par défaut. Une audiodescription est souvent encodée exactement comme la piste qu'elle double : sans l'étiquette, les deux porteraient le même nom.

Quand plusieurs fiches TMDB écrivent le **même titre autrement** (« Les Quatre Fantastiques » et « Les 4 Fantastiques »), ou quand plusieurs portent le **même titre** (« Dracula » en rend trois), le film est mis de côté et la question est posée **à la fin du passage**, dans le terminal : candidats numérotés, `Entrée` garde le premier, `i` laisse le film de côté, `q` arrête les questions. Une suite (« Iron Man 2 ») n'est pas une variante et ne demande rien. Hors terminal (sortie redirigée, CI) les films restent de côté au lieu de bloquer ; `--no-ask` reprend l'ancien comportement.

Le titre et l'année sont lus dans le nom — `Inception (2010)`. Un film coupé en plusieurs fichiers (`CD1`/`CD2`) est étiqueté en entier. Bandes-annonces, making-of et dossiers de bonus (`Extras`, `Featurettes`…) sont reconnus à leur **nom** : le poids ne décide de rien, un dessin animé de 1 Go est un film autant qu'un remux de 28 Go. Un préfixe d'ordre de saga (`1 - Iron Man`, demi-numéros compris : `1.5 - Dark Fury`) est reconnu et inscrit comme numéro dans la collection.

Un dossier de saga n'est pas une réunion de fichiers indépendants : c'est une **collection** TMDB. Les dossiers à plusieurs films sont donc réexaminés de l'intérieur — la saga est cherchée par le nom du dossier, puis parmi celles vers lesquelles plusieurs films pointent déjà, et les fichiers lui sont appariés un à un (numéro d'ordre d'abord, ressemblance ensuite ; chaque film ne servant qu'une fois, les titres muets héritent de ce qui reste). Un homonyme qui existe dans 900 000 films n'existe pas dans une saga de 26. `--no-saga` s'en passe.

Avec `--log FICHIER`, un **journal** est écrit : il donne le lien TMDB de chaque film trouvé, et groupe en fin de fichier ceux qui n'en ont pas — non associés, ou laissés en attente d'une réponse.

```powershell
python scripts\Video\Movies\Metadata.py --dir "D:\Films"                    # simulation
python scripts\Video\Movies\Metadata.py --dir "D:\Films" --apply            # applique
python scripts\Video\Movies\Metadata.py --dir "D:\Films\Dune (2021)" --tmdb-id 438631 --apply   # force l'id
python scripts\Video\Movies\Metadata.py --dir "D:\Films" --no-tag --artwork --apply   # folder.jpg seul, sans toucher aux .mkv
```

L'identifiant TMDB retenu est **inscrit dans le film** (tag Matroska `TMDB`, au format `movie/1234`) : au passage suivant il est relu, plus rien n'est cherché, et l'association survit au renommage. La relecture ne coûte un sous-processus de plus que sur les fichiers qui déclarent des tags — une médiathèque jamais étiquetée ne paie rien. Priorité : `--tmdb-id`, puis l'identifiant épinglé dans le **nom**, puis celui lu dans le **fichier**, puis la recherche.

Chaque personne du casting et de l'équipe (`DIRECTOR`, `WRITTEN_BY`, `ACTOR`, pour les films comme pour les épisodes) porte aussi son **identifiant TMDB**, en tag Matroska imbriqué sous le sien : `<Simple><Name>ACTOR</Name><String>Nom (Personnage)</String><Simple><Name>TMDB</Name><String>person/1234</String></Simple></Simple>`. La valeur du tag lui-même ne change pas ; un lecteur qui ne regarde que le premier niveau n'y voit aucune différence. Un fichier étiqueté avant cet ajout est signalé par `--verify` et réécrit au passage suivant. Le casting est plafonné à **50 acteurs** (dans l'ordre TMDB ; pour un épisode, les guest stars), sans option pour le changer : un fichier étiqueté avec l'ancien plafond de 20 est de même signalé par `--verify` et réécrit au passage suivant (ou, pour le casting seul, par `--credits-only`).

Chaque association est aussi **contrôlée** : un film dont la durée sur le disque sort de 75 % à 135 % de celle que TMDB annonce (à 10 min près), ou dont la fiche n'a presque aucun vote, est signalé sous `/!\`, repris en fin de passage sous `A VERIFIER` et marqué dans le journal (`--log`). Les versions longues et l'accélération PAL passent ; un court métrage homonyme pris pour le film, ou un fichier tronqué, ne passent pas. Un identifiant épinglé dans le nom n'est jamais remis en cause. Pour faire taire un doute **sans toucher au nom du fichier**, ajoute le film à `metadata.ok`, rangé à côté du journal (à la racine de `--dir` sans `--log`), comme `metadata.collections` et `metadata.titles` : une ligne par film, l'identifiant seul ou son lien TMDB recopié du journal, `#` pour un commentaire (`https://www.themoviedb.org/movie/1437733  # Bref. De bons amis, ok`). Ses doutes ne sont plus signalés ; rien d'autre ne change.

Comme toute la reconnaissance repose sur les noms, [Rename_Movies.py](scripts/Video/Movies/Rename_Movies.py) le remet d'aplomb depuis TMDB — et `--pin-id` y écrit l'identifiant, après quoi plus rien n'est cherché ni ne peut se tromper :

```powershell
python scripts\Video\Movies\Rename_Movies.py --dir "D:\Films"                    # simulation
python scripts\Video\Movies\Rename_Movies.py --dir "D:\Films" --apply --pin-id   # renomme et épingle
```

Un préfixe d'ordre de saga est conservé (`1 - Iron Man` → `1 - Iron Man (2008)`), les sous-titres suivent leur film en mode « `.mkv` à plat », et un identifiant déjà épinglé n'est jamais retiré.

Sous `--no-tag`, les films ne sont lus que pour leurs tags et leur durée, en Python pur : **ni MKVToolNix ni FFmpeg** ne sont nécessaires, et l'identifiant TMDB inscrit dans chaque film est repris sans recherche. La fiche n'est réécrite que si son contenu change, comme le journal demandé par `--log`. De quoi la tenir à jour en tâche planifiée sur le NAS qui héberge les films.

### Séries

Un sous-dossier `Saison N` par saison, les `.mkv` dedans, préfixés par leur numéro d'épisode. `--dir` peut aussi pointer directement sur un dossier de saison.

```powershell
python scripts\Video\TV_Shows\Rename_Episodes.py --dir "D:\Series\Ma Serie" --apply
python scripts\Video\TV_Shows\Metadata.py --dir "D:\Series\Ma Serie" --apply
```

Les sous-titres posés à côté d'une vidéo (`.srt`, `.ass`, `.idx`/`.sub`…) sont renommés avec elle, en conservant ce qui suit le nom : `S01E02.fr.forced.srt` → `02 - Titre.fr.forced.srt`.

La série est identifiée par une recherche TMDB sur le nom du dossier (celui du parent si `--dir` pointe sur une saison) : le résultat retenu est affiché, et les cas douteux — reboot portant le même nom, titre éloigné de la recherche — sont signalés. `--tmdb-id 1234` force l'identifiant quand la recherche se trompe ou ne trouve rien — et pour que ce soit **durable**, écris-le dans le nom du dossier : `Ma Serie [tmdbid-1396]` (ou `{tmdb-1396}`). Même chose côté films : `Dune (2021) [tmdbid-438631]`.

Un dossier `Specials` (ou `Hors-serie`) est traité comme la saison 0 de TMDB, où vivent les épisodes spéciaux.

### Musique

Un album est un dossier qui contient des `.flac` ou des `.mp3` — lui ou ses dossiers de disque (`CD1`, `CD2`…, `Disc 2 - Bonus`, ou nommés d'après le disque, `1 - La fête est finie` / `2 - Épilogue`, tant qu'ils se suivent de 1 à n) ; les dossiers d'artiste au-dessus ne font que ranger. La référence est [MusicBrainz](https://musicbrainz.org), ouvert et **sans clé**, et les pochettes viennent de [Cover Art Archive](https://coverartarchive.org).

```powershell
python scripts\Music\Metadata.py --dir "D:\Musique"                  # simulation
python scripts\Music\Metadata.py --dir "D:\Musique" --apply          # applique
python scripts\Music\Metadata.py --dir "D:\Musique" --verify         # vérifie seulement
```

L'album est cherché d'après les tags `ALBUM` et `ALBUMARTIST` de ses fichiers, puis d'après le nom du dossier (`1994 - Born Dead`, `Daft Punk - Discovery (2001) FLAC [...]`). Un album existe en autant d'**éditions** qu'il a connu de pressages, et seules comptent celles qui ont **exactement autant de pistes** que le dossier a de fichiers : c'est ce qui départage l'album du single de même nom, le CD de 17 pistes du pressage de 16. Parmi elles, l'édition officielle, en autant de disques que le dossier en range, sur CD ou en numérique plutôt qu'en vinyle — celui de *Human After All* a bien dix pistes, mais en deux faces de cinq —, de l'année annoncée, du pays `--country` (défaut `FR`), à défaut européenne puis mondiale. Deux albums **différents** du même titre qui tiennent tous les deux font l'objet d'une question en fin de passage, comme pour les films.

Chaque fichier est placé sur sa piste par son numéro (tags, dossier de disque, nom de fichier), puis par son titre ; un titre ou une durée qui ne collent pas sont signalés. Un seul fichier sans piste et l'album n'est **pas traité** : à moitié étiqueté, il aurait l'air fait.

Les tags s'écrivent sous les noms qu'emploie [Picard](https://picard.musicbrainz.org) : titre, artistes crédités (`ARTIST` avec leurs liaisons, `ARTISTS` un nom par artiste) et noms de tri, numéros et totaux, dates, genres votés, label, catalogue, code-barres, `ASIN`, `LANGUAGE` et `SCRIPT`, `DISCSUBTITLE` (le titre d'un disque), `COMPILATION` (posé quand la sortie est typée compilation, jamais retiré), `ALBUMARTISTS` (un nom par artiste de l'album), identifiants MusicBrainz. L'artiste d'une piste est celui de la piste sur l'édition ; quand le crédit de l'enregistrement nomme tous ces artistes et d'autres encore (`A` sur l'édition, `A & B` sur l'enregistrement), c'est le crédit de l'enregistrement qui est écrit. Un album déjà passé par Picard ne diffère en général que par ses genres. **Tout ce qui ne vient pas de MusicBrainz reste en place** : ReplayGain, paroles, notes, ISRC. Une clé n'est gérée que si la base lui donne une valeur — un genre écrit à la main survit à un album sans genre, et `--no-genres` les laisse tous —, sauf celles qui décrivent l'édition (label, code-barres, identifiants), qui mentiraient si elles restaient d'une autre.

**Imposer le nom d'un artiste.** MusicBrainz écrit parfois le même artiste de plusieurs façons d'un album à l'autre (`H.F. Thiéfaine`, `Thiéfaine`, `Hubert Félix Thiéfaine`), et la fiche de la médiathèque en fait alors plusieurs artistes. Un fichier `artist.txt` dans le dossier d'artiste, dont la première ligne est le nom voulu, le fixe pour tous les albums qu'il range (le plus proche de l'album l'emporte) ; `--artist "Hubert-Félix Thiéfaine"` fait de même pour tout `--dir`. Seul le crédit qui désigne cet artiste est réécrit, dans `ARTIST` et `ALBUMARTIST` : `Thiéfaine / Mairet` devient `Hubert-Félix Thiéfaine / Mairet`. Quand MusicBrainz crédite cet artiste « feat. » des invités de tout l'album (`Ultra Vomit feat. A, B, C`), ces invités disparaissent des tags : `Ultra Vomit`, comme sur les autres albums ; l'invité d'une seule piste reste. Les noms de tri restent ceux de MusicBrainz, et un album dont aucun crédit ne ressemble au nom le signale et garde ceux de MusicBrainz.

La pochette est ajoutée aux fichiers qui n'en ont pas : celle de l'édition, à défaut celle du release group. Une pochette déjà embarquée est gardée ; `--replace-cover` la remplace, `--no-cover` n'en ajoute aucune, `--image-size` choisit `250`, `500`, `1200` (défaut) ou `original`. `--verify` n'exige que la pochette que l'édition déclare : celle du release group peut ne pas exister.

**La pochette téléchargée devient un fichier.** Quand `Metadata.py` télécharge une pochette (aux pistes qui n'en ont pas, ou toutes avec `--replace-cover`), il l'enregistre aussi en `cover.jpg` — ou `cover.png`, selon l'image — dans le dossier de l'album, une seule fois par album et sans jamais écraser un fichier. C'est ce fichier que lira la fiche, et que l'on peut remplacer à la main ; au passage suivant il l'emporte sur toute autre pochette et plus rien n'est téléchargé. `--no-cover-file` s'en abstient. Le passage habituel suffit donc :

```powershell
python scripts\Music\Rename_Tracks.py --dir "D:\_Music" --apply
python scripts\Music\Metadata.py --dir "D:\_Music" --replace-cover --apply
```

Les albums qui portent déjà une pochette que `Metadata.py` n'a pas besoin de remplacer n'ont pas de fichier : `Cover.py --extract` (plus bas) leur en écrit un.

**Choisir soi-même la pochette.** Un fichier `cover.jpg` (ou `.jpeg`, `.png` ; aussi `folder`, `front`, `album`, `albumart`, casse libre) posé dans le dossier de l'album — à côté de `CD1`, `CD2`… pour un album en plusieurs disques, où il sert à tous les disques ; à défaut, le `cover.jpg` de chaque dossier de disque s'applique aux pistes de ce disque (`Cover.py` et `Metadata.py`) — est **la** pochette de l'album : elle l'emporte sur celle que portent déjà les pistes (un scan recto-verso, une image mal cadrée) comme sur celle de Cover Art Archive. La fiche de la médiathèque la lit directement, et `Metadata.py` l'embarque à la place de tout téléchargement. Pour n'appliquer **que** les pochettes, sans toucher à un tag ni interroger MusicBrainz :

```powershell
python scripts\Music\Cover.py --dir "D:\Musique"                  # simulation
python scripts\Music\Cover.py --dir "D:\Musique" --apply          # embarque cover.jpg dans chaque piste
python scripts\Music\Cover.py --dir "D:\Musique" --verify         # vérifie seulement (code 1 s'il reste un écart)
python scripts\Music\Cover.py --dir "D:\Musique\Eminem\1996 - Infinite" --apply   # un seul album
```

**Image mise aux normes.** Avant d'embarquer, `--apply` réduit l'image pour qu'elle tienne dans **1500x1500** (proportions gardées, jamais agrandie) si un côté dépasse, et la convertit en **JPEG** si ce n'est pas du JPEG (un PNG ; la transparence est perdue). Le fichier du dossier est **remplacé** par le résultat : `cover.png` devient `cover.jpg` et disparaît, un `cover.jpg` trop grand est réduit sur place, et l'original n'est pas gardé. Un JPEG déjà assez petit n'est jamais recompressé, donc un second passage ne change rien. Le résultat s'écrit sous un nom provisoire et n'est retenu qu'une fois contrôlé ; un échec laisse le fichier et les pistes intacts. Cela demande `ffmpeg` (sans lui, l'album concerné est signalé, code 1, et rien n'est touché) ; la simulation dit ce qui serait fait, et `--verify` compte comme écart un fichier à réduire ou à convertir.

**Récupérer les pochettes des albums déjà traités.** Leurs pistes portent une pochette, mais leur dossier n'a pas de fichier : `--extract` l'écrit en `cover.jpg` (ou `cover.png`, selon l'image) dans le dossier de chaque album qui n'en a pas. Un fichier cover existant n'est jamais remplacé, et les pistes ne sont pas touchées. Les albums sans pochette exploitable sont listés à la fin ; une image qui n'est pas typée « face » (un dos, un livret) est signalée.

```powershell
python scripts\Music\Cover.py --dir "D:\Musique" --extract            # simulation
python scripts\Music\Cover.py --dir "D:\Musique" --extract --apply    # écrit les cover.jpg manquants
```

Le chemin pour corriger les mauvaises pochettes (recto-verso, mal cadrées) : extraire, ouvrir les `cover.jpg`, remplacer à la main ceux qui ne vont pas, puis embarquer avec `Cover.py --apply`.

**Choisir entre plusieurs pochettes.** `--candidates` retrouve l'édition de chaque album sur MusicBrainz (comme `Metadata.py` : l'identifiant déjà dans les pistes ou le nom du dossier, sinon la recherche) et télécharge dans un sous-dossier `_covers/` de l'album toutes les pochettes de face que Cover Art Archive garde pour cette édition **et pour les autres éditions du même album**, sans limite de nombre, en taille d'origine sauf si `--image-size` (`250`, `500` ou `1200`) en demande une autre. Chaque nom dit d'où vient l'image : `01_FR-2013-CD_3000x3000.jpg` — le `01` est l'édition retenue, puis viennent les autres, les plus anciennes d'abord. Les images identiques entre elles ou au `cover.jpg` déjà là ne sont déposées qu'une fois ; rien n'est touché ailleurs (ni `cover.jpg`, ni les pistes), et un fichier déjà déposé n'est jamais écrasé. `--country` et `--no-cache` se comportent comme pour `Metadata.py`.

**Laisser le script choisir.** `--best` fait la même recherche que `--candidates` (l'édition retenue, puis les autres éditions du même album) mais télécharge toutes les pochettes de face, retient la meilleure et l'écrit en `cover.jpg` (ou `cover.png`). La meilleure : une image à peu près carrée (un scan recto-verso, deux fois plus large que haut, passe après), puis la plus grande jusqu'à 1500 px — au-delà elle est réduite de toute façon ; à égalité, l'édition retenue l'emporte, puis la plus ancienne. Le script ne voit pas l'image : le cadrage ou une pochette d'une autre version restent à ton œil, d'où `--candidates` pour trancher à la main. Un album qui a déjà un fichier cover (à la racine ou dans un dossier de disque) n'est jamais touché et Internet n'est pas interrogé pour lui. En simulation rien n'est téléchargé. Si un téléchargement échoue, rien n'est écrit pour cet album (la meilleure ne serait pas sûre) : relancer suffit. Les pistes ne bougent pas : `Cover.py --apply` embarque ensuite le fichier.

```powershell
python scripts\Music\Cover.py --dir "D:\Musique" --best --apply                                  # un cover.jpg par album qui n'en a pas
python scripts\Music\Cover.py --dir "D:\Musique\Eminem\1996 - Infinite" --candidates --apply   # dépose les pochettes dans _covers\
# ouvrir _covers\ dans l'Explorateur, copier la bonne image en cover.jpg dans le dossier de l'album
python scripts\Music\Cover.py --dir "D:\Musique\Eminem\1996 - Infinite" --apply                # l'embarque dans les pistes
python scripts\Music\Cover.py --dir "D:\Musique" --clean-candidates --apply                    # supprime les dossiers _covers
```

Un `cover.jpg` l'emporte sur un `cover.png` : si l'image choisie change de format, supprimer l'ancien fichier. Embarquer ne supprime jamais `_covers/` — un passage sur toute la médiathèque n'efface ainsi pas des candidates que l'on n'a pas encore regardées ; c'est `--clean-candidates` qui le fait (simulation sans `--apply`).

Une piste qui porte déjà exactement cette image n'est pas réécrite ; une autre image de face est remplacée, les images d'un autre type (dos, livret) sont gardées. Les albums sans fichier cover sont listés à la fin, pour savoir où en poser un. Seuls le JPEG et le PNG s'embarquent dans une piste : un `.webp`, `.gif` ou `.bmp` ne s'embarque pas dans un fichier audio (signalé). Une image de plus de 4 Mio est signalée, car l'Explorateur de Windows ne lit plus rien d'un `.flac` dont l'en-tête la dépasse.

L'identifiant de l'édition (`MUSICBRAINZ_ALBUMID`) est inscrit dans chaque fichier et relu au passage suivant. Priorité : `--mbid`, puis l'identifiant épinglé dans le nom du dossier (`2013 - Outrun [mbid-4e5d9f0c-09b6-42bf-b495-e2d7cc288bf6]`), puis celui que **tous** les fichiers déclarent, puis la recherche.

Aucun outil externe : le script lit et écrit lui-même les blocs du `.flac`. Tant que les tags tiennent dans le padding du fichier, seul l'en-tête est réécrit ; sinon — une pochette ajoutée, typiquement — le fichier est recopié à côté puis substitué, et le son ne bouge pas. La place laissée vide sur place est plafonnée à 64 Ko : l'Explorateur de Windows ne lit plus rien, ni tags ni miniature, d'un `.flac` dont le son commence au-delà de 4 Mio (mesuré à l'octet près), et c'est ainsi que les pistes de *Synthesis* avaient perdu leur pochette à l'affichage. Un fichier que son padding a fait passer au-delà est signalé par `--verify` et recopié par `--apply` ; une image embarquée assez lourde pour franchir seule la limite est signalée. Mesuré sur une médiathèque de 194 pistes : 167 écritures sur place, 27 recopies (les deux albums sans pochette), le son intact à l'octet près, et un `--verify` qui ne trouve plus rien ensuite ; sur un album recopié en entier, l'empreinte MD5 du son décodé par ffmpeg reste la même. Un fichier déjà conforme n'est jamais réécrit, d'où l'absence de `--skip-done`. MusicBrainz n'accepte qu'une requête par seconde : un premier passage coûte environ trois requêtes par album, les suivants sont servis par le cache. Un `.mp3` se traite de la même façon, avec les mêmes options : les tags vont dans son étiquette ID3v2, sous les noms de trames de Picard (`TXXX` « MusicBrainz Album Id »…, `UFID` pour l'enregistrement), les valeurs multiples — genres, labels, artistes — séparées par un octet nul, la pochette dans une trame `APIC`. Une étiquette ID3v2.3 est relue puis réécrite en 2.4, UTF-8 (l'Explorateur de Windows en lit titre, artiste, album, année, numéro de piste, genre et pochette) ; ses trames que le script ne gère pas — ReplayGain, paroles `USLT`, commentaires, notes — sont recopiées telles quelles. Un ID3v2.2, antérieur à 1999, est converti trame par trame en 2.4 (ce qui n'a pas d'équivalent est abandonné), et l'étiquette ID3v1 de fin de fichier n'est pas touchée. Tant que l'étiquette tient dans son padding, seule elle est réécrite ; sinon, ou si le fichier n'en avait pas, il est recopié à côté puis substitué, et le son reste identique à l'octet près. La durée d'un `.mp3` (lue dans l'en-tête Xing, sinon estimée sur le débit) sert, comme celle d'un `.flac`, à signaler une piste qui ne colle pas. Seuls les `.flac` et les `.mp3` sont écrits : un dossier de `.m4a`, `.ogg`… est signalé et laissé tel quel. Avec `--log FICHIER`, un journal donne le lien MusicBrainz de chaque album.

Pour les noms de fichiers, [Rename_Tracks.py](scripts/Music/Rename_Tracks.py) est le pendant de `Rename_Episodes.py` : chaque piste prend le nom `{numéro} - {titre}.flac` que donne MusicBrainz, le numéro sur autant de chiffres dans tout l'album.

```powershell
python scripts\Music\Rename_Tracks.py --dir "D:\Musique"                 # simulation
python scripts\Music\Rename_Tracks.py --dir "D:\Musique" --apply         # renomme
```

L'album est reconnu exactement comme par `Metadata.py` — mêmes éditions, même placement des fichiers, mêmes questions en fin de passage — et un album dont un seul fichier ne trouve pas sa piste n'est pas renommé du tout. Passé après `Metadata.py`, il ne cherche plus rien : l'identifiant est dans les fichiers. Un album en plusieurs disques rangés à plat préfixe le disque (`2-01 - Alive 1997.flac`) ; rangés dans `CD1`, `CD2`…, chaque dossier repart de `01`. Un `/` dans un titre devient `-` (`Robot Rock - Oh Yeah`), et les paroles `.lrc` posées à côté suivent leur piste. Les dossiers ne bougent pas : leur nom reste celui qu'on leur a donné.

**Compléter la discographie.** [Discography.py](scripts/Music/Discography.py) compare chaque dossier d'artiste à ce que MusicBrainz sait de lui et pose, pour chaque album qui manque, un fichier `{année} - {titre}` à côté des albums rangés — là où l'artiste range les siens : son dossier, ou `Albums/` s'il y met les siens. C'est ce nom que lit la fiche de l'artiste pour montrer les albums à acquérir, avec leur pochette.

```text
Radiohead/
    1995 - The Bends/            <- un album possédé : jamais touché
    1997 - OK Computer.jpg       <- un album qui manque, avec sa pochette
    2000 - Kid A                 <- un album qui manque, sans pochette (fichier vide, sans extension)
```

**La pochette** est celle que Cover Art Archive garde pour l'album (l'édition que MusicBrainz juge représentative), en JPEG ou PNG, à sa taille d'origine (le scan, souvent plusieurs Mo), sauf si `--image-size` demande `250`, `500` ou `1200` ; au-delà de 20 Mio, ce n'est pas une pochette. Faute de pochette, ou si le service ne répond pas, l'album est un fichier vide sans extension ; au passage suivant, ce fichier vide est **remplacé par la pochette** si elle existe alors. Une image ou un fichier non vide déjà là n'est jamais remplacé. `--no-covers` ne télécharge rien et ne pose que des fichiers vides ; la simulation ne télécharge rien non plus.

L'artiste est reconnu par l'identifiant MusicBrainz que portent les fichiers de ses albums (`Metadata.py` l'y a inscrit), sinon par recherche sur le nom du dossier — ou la première ligne de son `artist.txt`. Plusieurs artistes de ce nom sont une **question** de fin de passage (`--no-ask` garde le premier). Un album compte pour possédé qu'il soit un dossier, un fichier (vide, avec ou sans `.txt`) ou une image `AAAA - Titre` : seul le titre est comparé, l'année d'une réédition ou d'un autre format n'y change rien. Les sorties sans année sur MusicBrainz ne peuvent pas se nommer `AAAA - Titre` : elles sont comptées et laissées de côté.

Seuls les **albums** sont complétés par défaut ; `--cats` ajoute les `ep`, `single`, `live`, `compilation`, `soundtrack`, `remix`, `demo`, `other` (ou `all`), dont les fichiers vont dans un sous-dossier à leur nom (`EP/`, `Singles/`…) — celui où l'artiste range déjà les siens s'il existe. `--only "Radiohead"` ne complète que cet artiste, et crée son dossier s'il n'existe pas encore, sous le nom que lui donne MusicBrainz.

**Choisir la meilleure pochette.** `--candidates` ne pose aucun fichier d'album : pour chaque album que l'artiste n'a pas — même déjà déclaré par un fichier ou une image posés plus tôt —, il télécharge dans `_covers/<album>/`, dans le dossier de l'artiste, **toutes** les pochettes de face que Cover Art Archive garde pour **toutes** les éditions de cet album, sans limite de nombre, en taille d'origine sauf `--image-size`. Chaque nom dit d'où vient l'image : `01_FR-1997-CD_1400x1400.jpg` — le `01` est l'édition la plus ancienne. Les images identiques ne sont déposées qu'une fois, un fichier déjà déposé n'est jamais écrasé, et la simulation interroge MusicBrainz sans rien télécharger. Pour choisir : ouvrir `_covers\1997 - OK Computer\` dans l'Explorateur et copier la bonne image à côté des albums sous le nom de l'album (`1997 - OK Computer.jpg`), en remplaçant la pochette posée (si le format change, `.jpg` contre `.png`, supprimer l'ancienne). `--clean-candidates` supprime ensuite les dossiers `_covers/` (simulation sans `--apply`). Ni l'un ni l'autre ne va avec `--no-covers`.

```powershell
python scripts\Music\Discography.py --dir "D:\Musique"                             # simulation
python scripts\Music\Discography.py --dir "D:\Musique" --apply                     # pose pochettes et fichiers vides
python scripts\Music\Discography.py --dir "D:\Musique" --only "Radiohead" --apply  # un artiste, créé au besoin
python scripts\Music\Discography.py --dir "D:\Musique" --cats album,ep --apply     # albums et EP
python scripts\Music\Discography.py --dir "D:\Musique" --no-covers --apply         # fichiers vides seulement
python scripts\Music\Discography.py --dir "D:\Musique" --only "Radiohead" --candidates --apply   # dépose les pochettes entre lesquelles choisir
python scripts\Music\Discography.py --dir "D:\Musique" --clean-candidates --apply  # supprime les dossiers _covers
```

Un titre qui finit comme une extension (`Vol.2`) garde un `.txt` quand il n'a pas de pochette (`1999 - Vol.2.txt`) : sans lui, le nom serait lu comme `Vol` + `.2`. Les anciens `.txt` restent lus comme avant. Repasser le script ne pose que ce qui a manqué depuis, et il sort en **code 1** s'il reste un artiste sans fiche (introuvable, à confirmer, MusicBrainz injoignable) ou une écriture en échec.

### Livres, BD, comics et mangas

La bibliothèque est rangée **par section** — un dossier `Manga`, `BD`, `Comics`, `Artbook`, `Romans`… — et chaque section par **série** : un dossier par série (par auteur pour les romans) qui contient ses volumes, `.cbz` pour les bandes dessinées, `.epub` pour le reste. Un fichier posé seul dans une section (`Manuels/Un guide.epub`) est sa propre série, ceux de la racine forment la section « Autres », et les sous-dossiers d'une série (cycles, intégrales) en groupent les volumes à l'affichage.

Ces livres portent déjà leur fiche : `ComicInfo.xml` dans un `.cbz` (série, numéro, résumé, auteurs, éditeur, date, genres…), le `.opf` d'un `.epub` quand Calibre est passé par là. Il n'y a donc **rien à étiqueter** ici : media_library n'y écrit aucun tag, et [media_hub](../media_hub) les lit (`libraries/books/`). Les seuls scripts de livres contrôlent et nettoient les `.epub`.

**Contrôler les `.epub`.** [Verify_Epub.py](scripts/Books/Verify_Epub.py) ouvre chaque livre en lecture seule, sans Java ni EpubCheck, et nomme ce qui cloche : archive illisible ou entrée corrompue (CRC), `mimetype` absent, mal placé, compressé ou au mauvais contenu, entrées en double, conteneur ou `.opf` illisible, titre, langue ou identifiant manquant, fichier du manifeste absent, spine qui cite un inconnu, navigation absente (`nav` en EPUB 3, `toc` en EPUB 2), XHTML mal formé, liens et ancres qui ne mènent nulle part (pages et table des matières NCX), images et fichiers cités par un CSS (images, polices) qui n'existent pas, image dont le contenu n'est pas du type annoncé par le manifeste, accolades d'un CSS déséquilibrées, fichiers que le manifeste ne déclare pas, résidus. Ce n'est **pas** EpubCheck : ni schéma EPUB 3, ni grammaire du CSS (seulement ses accolades et ce qu'il cite), ni accessibilité — seulement ce qui fait qu'un livre s'ouvre ou non sur une liseuse, et qu'il tient ses promesses. Il sort en **code 1** s'il reste un livre en défaut et, avec `--log FICHIER`, écrit un journal des livres en défaut.

**Nettoyer les `.epub`.** [Clean_Epub.py](scripts/Books/Clean_Epub.py) fait trois corrections, chacune sans toucher au texte, aux images ni aux styles (`--fix` en choisit, les trois par défaut) :

| Correction | Ce qui change |
| --- | --- |
| `residues` | retire `__MACOSX/`, les `._*` d'AppleDouble, `.DS_Store`, `Thumbs.db`, `desktop.ini`, `iTunesMetadata.plist`, `iTunesArtwork` et `calibre_bookmarks.txt` — sauf si le manifeste du livre les déclare |
| `archive` | remet `mimetype` en première entrée, stocké, sans champ « extra », au contenu exact ; les doublons ne gardent que la dernière entrée, celle que lit un lecteur de zip |
| `metadata` | dans l'`.opf`, retire la date « zéro » de Calibre (`0101-01-01`) et les éléments Dublin Core vides ; le titre, la langue, l'identifiant et les champs `calibre:` (série, numéro) restent, et le reste du fichier reste identique à l'octet |

Rien n'est perdu en route : le livre est réécrit sous un nom provisoire (`.epub.part`), puis **contrôlé** — mêmes entrées à ce qui est retiré près, mêmes octets partout ailleurs, même fiche, aucun défaut de plus qu'avant. Au moindre écart, rien n'est remplacé. Sinon l'original passe en `Livre.epub.bak` (`.bak2`, `.bak3`… jamais par-dessus une sauvegarde ; `--no-backup` le supprime) et le livre propre prend sa place. Un livre déjà propre n'est pas réécrit, une archive illisible n'est pas touchée (code 1), et la simulation est le défaut.

```powershell
python scripts\Books\Verify_Epub.py --dir "D:\Livres"                        # contrôle, lecture seule
python scripts\Books\Clean_Epub.py --dir "D:\Livres"                         # simulation : dit ce qui serait nettoyé
python scripts\Books\Clean_Epub.py --dir "D:\Livres" --apply                 # nettoie, originaux gardés en .bak
python scripts\Books\Clean_Epub.py --dir "D:\Livres" --fix residues --apply  # seulement les résidus
```

Ce que `Clean_Epub.py` ne répare pas — fichiers du manifeste absents, liens ou images cassés, fichiers hors manifeste, XML cassé, archive abîmée — se corrige dans le livre (Calibre) ou se remplace (nouveau téléchargement, sauvegarde) : `Verify_Epub.py` le nomme.

### Convertir les AVI

Un `.avi` ne sait rien porter : ni jaquette, ni synopsis, ni identifiant TMDB. Tant qu'un film reste dans ce conteneur, `Metadata.py` n'a nulle part où écrire — [Avi_To_Mkv.py](scripts/Video/Avi_To_Mkv.py) fait donc la passe qui précède l'étiquetage. Rien n'est réencodé : les pistes sont recopiées telles quelles, à la vitesse du disque, et l'image comme le son ressortent identiques.

```powershell
python scripts\Video\Avi_To_Mkv.py --dir "D:\Films"                          # simulation
python scripts\Video\Avi_To_Mkv.py --dir "D:\Films" --apply                  # convertit
python scripts\Video\Avi_To_Mkv.py --dir "D:\Films" --apply --delete-source  # + efface l'.avi vérifié
```

Les sous-titres posés à côté sont embarqués au passage, et leur **encodage est mesuré fichier par fichier** : `mkvmerge` suppose de l'UTF-8, alors qu'un `.srt` d'époque est en général en `windows-1252` — et le malentendu ne se voit qu'aux accents cassés, souvent une fois l'original effacé. La langue est lue dans le suffixe du nom (`Film.fr.srt` → `fre`), `--sub-lang` tranche pour ceux qui n'en ont pas, et un `.sub` est laissé à son `.idx`, qui l'embarque déjà. `--subs none` les ignore, `--subs require` ne convertit que les films qui en ont.

La **durée** du `.mkv` produit est comparée à celle de la source (`--tolerance`, 2 s par défaut) : c'est ce qui attrape un index AVI qui ment ou un flux mal recopié, que `mkvmerge` ne signale pas toujours. `--delete-source` n'efface l'original qu'après ce contrôle — et réclame donc `ffprobe`. Le `.mkv` s'écrit d'abord sous un nom provisoire (`Film.mkv.part`) et ne prend son nom qu'une fois ce contrôle passé : un échec de `mkvmerge`, un écart de durée ou un Ctrl-C ne laissent aucun `.mkv` tronqué, que le passage suivant aurait pris pour un film déjà converti — et `--overwrite` ne détruit l'ancien qu'au moment de le remplacer. Avec `--log FICHIER`, un journal du passage est écrit, et le script sort en **code 1** s'il reste un fichier non converti.

`--lang` donne la langue des pistes audio (`fre` par défaut, code ISO 639-2 à trois lettres), `--default-audio` et `--default-sub` posent les drapeaux « piste par défaut », `--title` inscrit le nom du fichier comme titre du segment, et `--output-dir` écrit ailleurs qu'à côté de la source. `--overwrite` remplace un `.mkv` déjà présent (sans lui, le fichier est passé), `--sub-charset` fixe l'encodage de repli des sous-titres qui ne sont pas en UTF-8 (`windows-1252` par défaut) et `--log FICHIER` écrit le journal du passage. Le `.mkv` obtenu est prêt pour [Metadata.py](scripts/Video/Movies/Metadata.py), qui y écrira le reste.

### Convertir les MP4

Même passe pour les `.mp4`, avec [Mp4_To_Mkv.py](scripts/Video/Mp4_To_Mkv.py). Un `.mp4` sait porter une jaquette et quelques tags, mais à la mode iTunes : `Metadata.py` écrit des tags **Matroska**, et n'a donc nulle part où les poser tant que le film reste dans ce conteneur. Rien n'est réencodé non plus — les chapitres suivent, la jaquette et les tags iTunes sont laissés derrière, puisque `Metadata.py` les réécrit ensuite depuis TMDB.

```powershell
python scripts\Video\Mp4_To_Mkv.py --dir "D:\Films"                          # simulation
python scripts\Video\Mp4_To_Mkv.py --dir "D:\Films" --apply                  # convertit
python scripts\Video\Mp4_To_Mkv.py --dir "D:\Films" --apply --delete-source  # + efface le .mp4 vérifié
```

Une différence de fond avec les `.avi` : un `.mp4` **déclare souvent la langue de ses pistes**, là où un `.avi` n'en dit jamais rien. Elle est donc gardée telle quelle, et `--lang` ne sert qu'aux pistes qui n'en ont pas (`und`) — sans quoi un rip anglais correctement étiqueté ressortirait en français. `--force-lang` réétiquette tout, pour un fichier qui se trompe, et le bilan de chaque conversion dit quelles langues ont été conservées.

Les sous-titres **déjà dans le `.mp4`** (tx3g) sont recopiés par `mkvmerge` sans qu'on ait rien à demander, et comptent pour `--subs require` ; ceux posés à côté sont traités exactement comme pour un `.avi`, encodage mesuré fichier par fichier. Le reste est identique — contrôle de durée (`--tolerance`), `--delete-source` après vérification, code de sortie **1** s'il reste un fichier non converti. Seule l'extension `.mp4` est prise : un `.m4v` est le même conteneur sous un autre nom, mais le renommer se voit, alors que l'embarquer en silence ne se verrait pas.

### Convertir les WAV en FLAC

Un `.wav` ne sait presque rien porter : ni pochette, ni identifiant MusicBrainz, des tags que la plupart des lecteurs ignorent — et il pèse en général près du double du même son en FLAC. [Music/Metadata.py](scripts/Music/Metadata.py) n'a donc nulle part où écrire tant qu'une piste reste dans ce conteneur : [Wav_To_Flac.py](scripts/Music/Wav_To_Flac.py) fait la passe qui précède l'étiquetage.

```powershell
python scripts\Music\Wav_To_Flac.py --dir "D:\Musique"                          # simulation
python scripts\Music\Wav_To_Flac.py --dir "D:\Musique" --apply                  # convertit
python scripts\Music\Wav_To_Flac.py --dir "D:\Musique" --apply --delete-source  # + efface le .wav vérifié
```

**FLAC plutôt que MP3** : c'est le seul des deux qui rende exactement le son d'origine. Un `.wav` sort d'un CD ou d'une captation, et il n'en existe souvent plus qu'une copie : l'encoder en MP3 jetterait pour toujours ce que l'oreille ne remarque pas aujourd'hui, alors qu'un `.flac` se transcode en MP3 le jour où il en faut un. `Metadata.py`, `Rename_Tracks.py` et `Recap.py` lisent les deux de la même façon.

« Sans perte » est **vérifié, pas supposé** : le son décodé du `.wav` et celui du `.flac` produit sont comparés par empreinte (MD5 des échantillons), et le `.flac` n'existe qu'à cette condition. `--delete-source` n'efface l'original qu'ensuite. Seuls les `.wav` en **entiers 16 ou 24 bits** sont pris : `ffmpeg` arrondirait en silence un `.wav` en virgule flottante ou en 32 bits, qui est donc laissé tel quel avec la raison au bilan. Comme pour les films, le `.flac` s'écrit d'abord sous un nom provisoire (`Piste.flac.part`) : un échec, une empreinte différente ou un Ctrl-C ne laissent aucun `.flac` tronqué, que le passage suivant aurait pris pour une conversion déjà faite.

Les tags du `.wav` (titre, artiste, album, année, numéro de piste…) suivent quand il en a ; `Metadata.py` les remplace ensuite depuis MusicBrainz, et ajoute la pochette. `--compression` (de 0 à 12, 8 par défaut) ne change que la taille et le temps de calcul, jamais le son. `--output-dir`, `--overwrite`, `--no-recursive` et `--log` fonctionnent comme pour les films. Avec `--log FICHIER`, un journal du passage est écrit, et le script sort en **code 1** s'il reste un fichier non converti.

### Faire une copie MP3 de la bibliothèque FLAC

Le FLAC reste la copie de référence ; [Flac_To_Mp3.py](scripts/Music/Flac_To_Mp3.py) en tire une copie de poche, pour un téléphone, un autoradio ou une clé USB. Les `.mp3` sont écrits **sous `--output-dir`, dans la même arborescence** (`Artiste\Album\01 - Titre.mp3`), et rien n'est jamais écrit, renommé ni effacé sous `--dir`. Un `--output-dir` placé dans `--dir` est refusé : les `.mp3` se mêleraient aux `.flac`.

```powershell
python scripts\Music\Flac_To_Mp3.py --dir "D:\Musique" --output-dir "E:\Musique MP3"            # simulation
python scripts\Music\Flac_To_Mp3.py --dir "D:\Musique" --output-dir "E:\Musique MP3" --apply    # convertit
python scripts\Music\Flac_To_Mp3.py --dir "D:\Musique" --output-dir "E:\Musique MP3" --apply --quality v0
```

**320 kb/s à débit constant** par défaut (LAME, par `ffmpeg`) : le plus haut débit du MP3, que tous les appareils lisent. **`--quality v0`** choisit le meilleur réglage à débit variable de LAME, autour de 245 kb/s : le même son à l'oreille, pour environ un quart de place en moins, mais quelques vieux appareils affichent mal la durée d'un fichier à débit variable. Changer de réglage ne refait pas les `.mp3` déjà écrits : il faut `--overwrite` pour cela. Un `.flac` en haute résolution est ramené à 48 kHz (44,1 kHz pour 88,2 et 176,4 kHz), le plus haut que le MP3 connaisse.

`ffmpeg` n'encode que le son ; **tous les tags** du `.flac`, identifiants MusicBrainz compris, et ses images sont ensuite écrits en ID3v2.4 par `libraries/music/mp3.py`, comme `Metadata.py` et Picard les écrivent. Seul `ENCODER`, qui nomme le logiciel qui a encodé le `.flac`, ne suit pas. La **pochette posée à côté des pistes** (`cover.jpg`, `folder.png`…, les noms que lit `Cover.py`) est recopiée telle quelle dans le dossier de l'album sous `--output-dir` ; pour un album en plusieurs disques (`CD1`, `CD2`…) sans pochette propre, c'est celle du dossier de l'album. Elle est recopiée de nouveau dès qu'elle change (taille ou date, à 2 s près pour une clé en FAT32), sans `--overwrite`.

Les **`.mp3` déjà rangés sous `--dir`** (un album qu'on n'a qu'en MP3) sont **recopiés tels quels**, sans réencodage, au même endroit sous `--output-dir`, avec leur pochette : la copie MP3 contient toute la bibliothèque, pas seulement sa part en FLAC. Comme les pochettes, ils sont recopiés de nouveau quand ils changent. Un `.mp3` qui porte le nom d'un `.flac` du même dossier n'est pas recopié : la conversion du `.flac` prend sa place. Une bibliothèque sans aucun `.flac` se recopie sans `ffmpeg`.

Le `.mp3` s'écrit d'abord sous un nom provisoire (`Piste.mp3.part`) et ne prend son nom qu'une fois **contrôlé** : chaîne de trames saine de bout en bout (le contrôle de `Verify_Mp3.py`) et durée égale à celle du `.flac`, à une demi-seconde près. Un `.mp3` déjà présent est laissé tel quel : relancé après l'ajout d'albums, le script ne convertit que les nouveautés. `--overwrite` réencode tout, par exemple après avoir corrigé les tags des `.flac`. `--no-recursive` et `--log` fonctionnent comme ailleurs, et le script sort en **code 1** s'il reste un fichier non converti.

### Vérifier les fichiers

Un `.mkv` peut se lire du début à la fin et avoir le conteneur abîmé — une fin de fichier écrite à moitié après une coupure, par exemple. `mkvpropedit` s'en plaint alors à chaque passage (« erreur dans la structure du fichier Matroska à la position … ») et **rien d'autre ne le dit** : mesuré sur des fichiers volontairement cassés, `mkvmerge` (même en démultiplexant tout vers `NUL`) et `mkvinfo` se resynchronisent en silence et sortent en code 0.

```powershell
python scripts\Video\Verify_Mkv.py --dir "D:\Films"                # contrôle rapide
python scripts\Video\Verify_Mkv.py --dir "D:\Films\Ghibli" --full  # toute la chaîne, clusters compris
python scripts\Video\Verify_Mkv.py --dir "D:\Films" --repair       # contrôle puis remultiplexe
python scripts\Video\Verify_Mkv.py --dir "D:\Films" --no-recursive # cet étage seul
```

[Verify_Mkv.py](scripts/Video/Verify_Mkv.py) suit lui-même la chaîne des éléments EBML, en lecture seule. Par défaut il s'en tient aux points de repère — l'index, la table Cues, la queue du fichier — dont le prix **ne dépend pas de la taille du film** : mesuré sur un partage réseau, 489 films et 4,49 To en 15 minutes (dont les deux tiers passés dans la lecture d'en-tête par `mkvmerge`). `--full` descend dans les clusters, mais lit chaque fichier en entier (compter ~10 s par Go sur un partage réseau) ; il voit alors tout ce que voit `mkvpropedit`, plus la troncature.

`--dir` est parcouru **récursivement**, comme partout ailleurs. `--no-recursive` s'en tient aux `.mkv` posés directement dedans : de quoi contrôler l'étage d'une médiathèque — les films rangés à plat — sans relire les dossiers de films qu'elle contient, ni les repasser après coup un par un.

`--repair` remultiplexe les fichiers en défaut : `mkvmerge` réécrit le film proprement à côté (sous le nom provisoire `Film.mkv.part`, effacé quoi qu'il arrive), le résultat est contrôlé à son tour, et l'original n'est remplacé que s'il ressort sain — identifiant TMDB, jaquette, titre du segment, noms de pistes et statistiques sont conservés. Au moindre échec l'original reste en place. Quand le remux le remplace, l'original abîmé est **gardé à côté** sous `Film.mkv.orig` (`.orig2`… si un plus ancien y est déjà) : sur un fichier abîmé, `mkvmerge` peut ne récupérer qu'une partie du film, et l'original est alors tout ce qui reste de la suite. À supprimer à la main une fois les films vérifiés. Avec `--log FICHIER`, un journal du passage est écrit, et le script sort en **code 1** s'il reste un fichier abîmé.

### Vérifier les pistes

Une piste abîmée se lit presque toujours jusqu'au bout : le lecteur saute ce qu'il ne comprend pas, et le défaut ne se remarque qu'à l'écoute. Un script par format, parce que ce qu'on peut en dire est très différent. Tous deux sont **en lecture seule** — une piste abîmée ne se répare pas, elle se remplace (nouveau rip, sauvegarde) —, sortent en **code 1** s'il en reste une, et, avec `--log FICHIER`, écrivent un journal des pistes en défaut. `--dir` est parcouru récursivement, `--no-recursive` s'en tient à l'étage.

```powershell
python scripts\Music\Verify_Flac.py --dir "D:\Musique"                  # contrôle rapide
python scripts\Music\Verify_Flac.py --dir "D:\Musique\Radiohead" --full # CRC de chaque trame + empreinte MD5
python scripts\Music\Verify_Mp3.py --dir "D:\Musique"                   # chaîne de trames
python scripts\Music\Verify_Mp3.py --dir "D:\Musique" --no-recursive    # cet étage seul
```

| | [Verify_Flac.py](scripts/Music/Verify_Flac.py) | [Verify_Mp3.py](scripts/Music/Verify_Mp3.py) |
| --- | --- | --- |
| **Rapide** (défaut, sans outil externe) | l'en-tête, puis la **queue** du fichier : la dernière trame doit être complète (son CRC-16 est bon) et s'arrêter à l'échantillon exact que `STREAMINFO` annonce — voit un fichier coupé où que la coupure tombe, même juste entre deux trames | toute la **chaîne de trames**, de l'étiquette ID3 à la fin : une trame coupée, un trou, du bruit au milieu ou à la fin, et le nombre de trames que l'en-tête Xing/Info annonce |
| **`--full`** (`ffmpeg`) | le CRC de **chaque** trame, puis l'empreinte **MD5** du son décodé comparée à celle de `STREAMINFO` (16 et 24 bits, mono ou stéréo) — ce que fait `flac -t` | toute erreur de décodage, en plus : mesuré, il ne voit rien de plus sur des fichiers coupés ou troués |
| **Coût** | la queue seulement ; `--full` lit et décode tout | le fichier en entier (ils sont petits) ; `--full` le décode en plus |

Ce que ni l'un ni l'autre ne voit : **un octet altéré dans le son d'un `.mp3`**. Le format n'a aucune somme de contrôle (hors un CRC optionnel que presque aucun encodeur ne pose) et le décodeur accepte n'importe quel octet. Seul un `.flac` se vérifie à l'octet près — et seulement avec `--full` pour une trame abîmée au milieu : mesuré sur des fichiers volontairement abîmés, le contrôle rapide attrape les fichiers coupés mais pas un octet changé, que `--full` attrape par le CRC de la trame.

`ffmpeg` n'est requis que pour `--full`, et **il faut le régler** : il sort en code 0 sur un `.flac` dont un octet a changé, sauf avec `-err_detect +crccheck+bitstream+buffer+explode`, que les scripts passent eux-mêmes. Un `.flac` sans empreinte dans `STREAMINFO` (certains encodeurs ne la calculent pas), en 20 ou 32 bits ou en multicanal n'est contrôlé que par ses CRC.

### Options communes

`--verify` et `--skip-done` comparent aussi **les tags écrits** (synopsis, casting, genres, dates) à ce que TMDB donne aujourd'hui : un fichier étiqueté par une version plus ancienne, ou dont les tags ont été perdus, est signalé au lieu d'être déclaré conforme. Cette relecture coûte un appel à `mkvextract` par fichier, donc elle n'a lieu qu'avec ces deux options.

Les `Metadata.py` sortent en **code 1** s'il reste quelque chose à corriger — fichiers non conformes en `--verify`, écritures en échec en `--apply` — et le résument en dernière ligne, de quoi les enchaîner dans un script. Il en va de même pour ce qui reste **sans fiche** : un film ou un album que le script n'a pas pu associer, une saison ou un film pour lesquels TMDB n'a pas répondu, un album pour lequel MusicBrainz n'a pas répondu — `Movies/Metadata.py`, `Movies/Rename_Movies.py`, `TV_Shows/Metadata.py`, `TV_Shows/Rename_Episodes.py`, `Music/Metadata.py` et `Music/Rename_Tracks.py` sortent alors en code 1 et le disent sur une ligne `À CORRIGER`. Sans cela, une panne réseau pendant la tâche planifiée du NAS passerait pour un succès. Des fichiers qu'il reste à renommer, en simulation, n'en sont pas.

Les réponses de TMDB et de MusicBrainz sont gardées **7 jours** dans `%LOCALAPPDATA%\media_library\tmdb` et `…\musicbrainz` (`~/.cache/media_library/…` ailleurs) — jamais à côté de la médiathèque. Repasser sur une grosse collection ne refait donc pas tous les appels : mesuré sur 8 requêtes, 416 ms contre 56 ms. `--no-cache` ignore ce qui est en cache et le rafraîchit ; supprimer le dossier est sans conséquence, il se reconstruit tout seul.

**Apostrophes et guillemets droits.** MusicBrainz et TMDB écrivent souvent l'apostrophe typographique (`C’est`) et les guillemets courbes (`“Le Parrain”`), rarement les droits. Tout ce que `Movies/Metadata.py`, `TV_Shows/Metadata.py` et `Music/Metadata.py` écrivent — titres, synopsis, casting, album, artistes, label… — reçoit l'apostrophe `'` et le guillemet `"` droits, pour qu'un titre se cherche et se compare de la même façon partout. Les « » du français restent, et un texte qui contient un guillemet simple ouvrant (`‘mot’`) garde ses apostrophes pour ne pas dépareiller la paire. Une médiathèque déjà étiquetée se met à jour d'elle-même : `--verify` et `--skip-done` voient les titres à apostrophe courbe comme non conformes, et le passage suivant les réécrit. Les noms de fichiers ne changent pas.

**La casse des titres français.** TMDB écrit ses titres français à l'anglaise (`28 Ans plus tard : Le Temple des morts`), ton fichier à la française (`28 ans plus tard - Le temple des morts`) — et rien ne dit lequel est juste : `American History X` doit garder ses majuscules, `Le voyage de Chihiro` son nom propre. Quand le titre TMDB et ton nom de fichier ne diffèrent que par la casse, `Movies/Metadata.py` (le titre du film) et `TV_Shows/Metadata.py` (le nom de la série, d'après son dossier) **posent la question une fois par titre** : Entrée prend la casse de ton fichier pour un titre français, celle de TMDB pour un titre anglais. La réponse est mémorisée dans `metadata.titles`, à côté du journal donné par `--log`, ou à la racine de `--dir` sans lui (`28 Ans plus tard => 28 ans plus tard`, une ligne par titre, modifiable à la main ; supprime la ligne pour que la question soit reposée). Le nom du fichier peut n'être qu'un morceau du titre (`La naissance d'un empire` pour `300 : La Naissance d'un Empire`). Hors terminal, sous `--no-ask`, `--verify` ou `--no-tag`, rien n'est demandé et le titre TMDB est gardé : le script le dit sur une ligne `[CASSE]`. Les titres d'épisodes ne sont pas concernés.

**Choisir le titre de la collection.** Le titre de saga inscrit dans le film ne garde jamais le `- Saga` que TMDB ajoute en français. Pour le reste, `Movies/Metadata.py` te laisse choisir, une fois par collection, entre le nom TMDB, ce nom sans son `Collection` final (`Iron Man Collection` → `Iron Man` ; `The Criterion Collection` doit pouvoir rester entier), **le nom de ton dossier de saga** quand il en diffère (`28`, `Marvel`…) et un titre que tu tapes (`autre`). Entrée prend la proposition marquée `(défaut)`, `t` prend le défaut pour cette question **et toutes les suivantes** (casse des titres comprise : sur une grosse médiathèque, une centaine de questions), `i` laisse de côté, `q` arrête les questions ; la réponse est mémorisée dans `metadata.collections` (`Iron Man Collection => Marvel`, modifiable à la main) et vaut pour tous les films de la collection. Hors terminal, sous `--no-ask` ou `--verify`, rien n'est demandé et le nom TMDB est gardé : le script le dit sur une ligne `[COLLECTION]`.

**Ne changer que les titres.** `Movies/Metadata.py --title-only` ne modifie, dans un film déjà étiqueté, que le titre du conteneur et les tags `TITLE` (film, et collection si le fichier en porte un). Les tags sont relus tels quels et réécrits à l'identique, le `TITLE` excepté : synopsis, casting, identifiant TMDB, statistiques de pistes, noms de pistes, drapeaux, date et jaquette ne bougent pas — mesuré sur un vrai `.mkv` étiqueté par une passe complète. Un second passage ne change plus rien. C'est la commande à lancer après avoir arrêté une casse ou un titre de collection, sans réécrire toute la médiathèque ; la simulation (sans `--apply`) et `--verify` listent les écarts de titre sans rien écrire. Un fichier jamais étiqueté est signalé `[SANS TAGS]` et laissé tel quel : lance d'abord une passe complète. Incompatible avec `--no-tag`.

**Ne mettre à jour que le casting.** `Movies/Metadata.py --credits-only` et `TV_Shows/Metadata.py --credits-only` ne remplacent, dans un fichier déjà étiqueté, que les tags `DIRECTOR`, `WRITTEN_BY` et `ACTOR` (avec l'id TMDB de chacun) par ceux de la fiche TMDB. Même principe que `--title-only` : les tags sont relus tels quels et réécrits à l'identique, les personnes exceptées ; titre (celui du conteneur compris), synopsis, identifiant TMDB, statistiques de pistes, noms de pistes, drapeaux, date et jaquette ne bougent pas — un seul appel à `mkvpropedit --tags`, sans remux. C'est la commande à lancer après avoir relevé le plafond du casting (50 acteurs), au lieu de relancer une passe complète. Un fichier jamais étiqueté est signalé `[SANS TAGS]` et laissé tel quel (code de sortie 1) ; une fiche TMDB sans aucune personne ne vide pas un casting déjà écrit (`[SANS CASTING]`). La simulation et `--verify` listent les écarts sans rien écrire. Incompatible avec `--no-tag` (et, pour les films, avec `--title-only`).

`--skip-done` saute ce qui est déjà conforme, `--language` change la langue TMDB (défaut `fr-FR` ; c'est elle qui détermine le pays de la date de sortie retenue pour les films), et les `--no-*` (`--no-cover`, `--no-date`, `--no-audio-names`, `--no-sub-names`, `--no-flags`, `--no-stats`) désactivent chacun une catégorie d'écriture. Pour les séries, `--match-threshold` (de 0 à 1, `0.55` par défaut) règle le score minimal d'une association par titre — `Metadata.py` comme `Rename_Episodes.py` — et `--series-name` impose le nom de la série. La taille des images TMDB se règle par `--image-size` (jaquette), `--still-size` (vignettes d'épisodes), `--profile-size` (portraits du casting) et, pour les films, `--poster-size` (affiches du récap). `--help` liste le reste.

## Lire la médiathèque

media_library ne génère plus de pages. La lecture (web, TV, lecteur audio et visionneuse de livres) est le travail de **media_hub**, un serveur qui tourne sur le NAS : il indexe les dossiers en lisant les tags que ces scripts ont écrits (identifiant TMDB, synopsis, casting, jaquette, `MUSICBRAINZ_ALBUMID`, `ComicInfo.xml`…) et sert films, séries, animations, musique et livres. Le contrat entre les deux est donc **les fichiers eux-mêmes** : un fichier bien étiqueté ici se présente bien là-bas.

## Tests

```powershell
python -m unittest discover -s tests -t .
```

Ils tournent aussi sur chaque push et chaque PR (Windows et Linux, Python 3.14 et 3.15) via [GitHub Actions](.github/workflows/tests.yml).

Ils couvrent la partie qui casse en silence — analyse des noms, tags produits, comparaison à l'état visé, erreurs TMDB, cas tordus du renommage — sans réseau ni outil externe.

## Agents Claude Code

Quatre agents spécialisés (films et séries, musique, tests, relecture) et cinq skills (`/check`, `/new-script`, `/ship`, `/merged`, `/ub-mode`) sont dans `.claude/` : voir [docs/agents.md](docs/agents.md). Ce qui a été tranché : [docs/decisions.md](docs/decisions.md). Ce qu'il reste à faire est dans Notion ([docs/TODO.md](docs/TODO.md) y renvoie).

## Licence et données

Le code est publié sous licence [MIT](LICENSE).

Les données qu'il écrit dans les fichiers ont leurs propres conditions :

- This product uses the TMDB API but is not endorsed or certified by [TMDB](https://www.themoviedb.org). Les titres, synopsis, affiches et portraits des films et des séries viennent de TMDB.
- Les métadonnées musicales viennent de [MusicBrainz](https://musicbrainz.org), les pochettes de [Cover Art Archive](https://coverartarchive.org) (chacune garde la licence que son auteur lui a donnée).
- Les résumés d'artistes (`libraries/music/artistinfo.py`) viennent de Wikipédia, sous licence CC BY-SA.
- MKVToolNix et FFmpeg sont lancés comme programmes séparés, jamais intégrés au code : leurs licences ne s'appliquent pas à ce dépôt.
