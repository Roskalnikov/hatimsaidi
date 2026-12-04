# Site de Hatim Saidi

Le site rassemble la chaîne, les séries, les articles, les textes des épisodes et les livrets. Il se met à jour tout seul : toutes les 6 heures il va chercher les nouvelles vidéos longues de la chaîne (les Shorts sont ignorés).

## Mise en ligne (une seule fois, une dizaine de minutes)

1. Crée un compte sur github.com si tu n'en as pas.
2. Crée un dépôt **public** : bouton « New repository », nom par exemple `hatimsaidi`, puis « Create repository ».
3. Dans le dépôt : « uploading an existing file » (ou « Add file » → « Upload files »), glisse **tout le contenu** de ce dossier, puis « Commit changes ».
   Si le dossier `.github` n'est pas passé : « Add file » → « Create new file », tape le nom `.github/workflows/site.yml`, colle le contenu du fichier du même nom, puis « Commit changes ».
4. « Settings » → « Pages » → Source : **GitHub Actions**.
5. Onglet « Actions » → « site » → « Run workflow ». Une ou deux minutes plus tard, le site est en ligne à `https://TON-NOM.github.io/hatimsaidi/`.
6. Mets cette adresse dans `data/site.json`, champ `"url"` (sans `/` à la fin). Elle sert aux aperçus de liens sur Facebook et WhatsApp, et au bouton « شاركه على فيسبوك » des articles.

## Au quotidien

- **Vidéos** : rien à faire. Une vidéo rejoint sa série dès que tu l'ajoutes à la playlist correspondante sur YouTube. Avant cela, elle est classée d'après son titre.
- **Article** : crée un fichier dans `content/articles/`, nommé `AAAA-MM-JJ-un-nom.md` (lettres latines et tirets, sans espaces), sur le modèle de `content/articles/_modele.md`.
  Une ligne = un paragraphe. `> ` au début d'une ligne : citation. `## ` : intertitre.
- **Texte d'un épisode** : même chose dans `content/texts/`, avec la ligne `video:` qui contient l'identifiant YouTube (les 11 caractères après `watch?v=`). Le lien « اقرأ النص » apparaît alors sous la vidéo dans l'onglet des épisodes.
- **Nouveau livret** : ajoute la couverture (jpg) et le PDF dans `static/books/`, puis un bloc dans `data/books.json` en copiant celui d'Ivan Karamazov.
- **Version papier** : quand le lien de ta boutique existe, mets-le dans `"shop"` de `data/books.json`. Le bouton « اطلب النسخة الورقية » s'active.

Chaque modification envoyée sur GitHub relance la construction du site.

## Réglages

- `data/site.json` : nom, devise, textes de présentation, liens des réseaux, et aussi :
  - `"featured"` : l'identifiant d'une vidéo à épingler en haut de l'accueil. Vide, l'accueil montre la plus récente en dehors des vidéos-réponses (`"featured_skip"`).
  - `"start"` : les quatre vidéos de « ابدأ من هنا », avec la petite phrase qui dit pourquoi.
  - `"rhythm"` : le rythme de la semaine affiché sous les séries.
  - `"bio"` : ton texte de l'onglet « عنّي », un paragraphe par ligne.
- Chaque épisode a sa page, avec le lecteur, le résumé et les chapitres tirés de sa description YouTube. Les nouvelles vidéos les reçoivent toutes seules ; pour corriger un résumé, modifie `"summary"` dans `data/videos.json`.
- Articles, textes et épisodes ont aussi une page simple (dossiers `a/`, `t/`, `e/` du site) que Google peut lire et que Facebook ou WhatsApp affichent avec un aperçu. Le plan du site (`sitemap.xml`) se crée dès que `"url"` est rempli.
- `data/series.json` : les 4 séries telles que tu les présentes dans la description de la chaîne, et les playlists YouTube qui les composent. `hide` : identifiants de vidéos à ne pas montrer.
- Durée des nouvelles vidéos (facultatif) : les flux YouTube ne la donnent pas. Avec une clé YouTube Data API (gratuite, sur console.cloud.google.com), ajoutée dans « Settings » → « Secrets and variables » → « Actions » → « New repository secret » sous le nom `YT_API_KEY`, les durées s'affichent. Sans clé, les nouvelles vidéos s'affichent sans durée.
- Nom de domaine (par exemple hatimsaidi.com) : « Settings » → « Pages » → « Custom domain ». Pense alors à mettre la nouvelle adresse dans `"url"`.

## Tester sur ton PC

Avec Python installé, dans ce dossier :

```
python scripts/build.py
python -m http.server 8000 -d _site
```

puis ouvre http://localhost:8000. Pour récupérer les nouvelles vidéos à la main : `python scripts/fetch_videos.py`.
