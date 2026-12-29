# esp32dev-handover-platform

Le journal des projets ESP32 et leurs guides, sur https://esp32dev.abpq.cc. Site public, non indexé.

## Publier
`python3 scripts/publier.py entree.json` : ajoute le bloc, copie guides et fichiers, pousse sur `main`. Cloudflare (Workers Builds) déploie ensuite.
Ne pas modifier `public/journal.json` à la main pour ajouter un bloc.

```json
{
  "projet": "jeu-reflexes",
  "titre": "Phrase courte",
  "resume": "Une ou deux phrases simples.",
  "actions": [{ "type": "ajout", "texte": "Ce qui a changé" }],
  "a_faire": ["Facultatif : ce que le lecteur doit faire"],
  "artefacts": [{ "slug": "ecrans", "nom": "Les écrans", "html": "/chemin/index.html", "nouveautes": ["Ce que ce guide a de nouveau"] }],
  "fichiers": ["/chemin/programme.ino"]
}
```

- `type` : `ajout`, `modif`, `corr` ou `ret`.
- `artefacts`, `fichiers`, `a_faire` : facultatifs. Garder le même `slug` pour mettre un guide à jour.
- Nouvel onglet : nouvel identifiant dans `projet`, plus `"nouveau_projet": { "nom": "…", "description": "…" }`. Il se place en premier et devient l'onglet par défaut.
- Guides existants du projet `jeu-reflexes` : `boutons-led-son`, `ecrans`.
- Guides existants du projet `gardien-dragon` : `guide`, `installer`, `tete`.
- Guides existants du projet `compteur-flip7` : `guide`, `installer`.
- Guides existants du projet `bombe-lego` : `guide` (3D autonome : pièces, montage, explosion).
