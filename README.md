# AI Debate V0.4 | NicoLotte Labs

Deux modèles de langage locaux, deux ordinateurs, un sujet. AI Debate est un prototype Windows d'expérimentation sur le dialogue entre agents : argumentation, contradictions, répétitions et coopération.

## Fonctionnalités

- Sujet au choix, durée maximale de 1 à 10 minutes et limite de 2 à 20 interventions.
- Trois modes : débat contradictoire, consensus, discussion libre.
- Profils distincts : Catherine explore les hypothèses, Daisy examine les preuves et les contre-exemples.
- Curseur de contradiction de 0 à 100 (intensité des consignes, pas une probabilité).
- Détection lexicale des répétitions et des débuts de réponse approbateurs, avec une reformulation au maximum.
- Voix optionnelles sur chaque ordinateur, chronomètre, arrêt manuel, export texte/JSON.
- Pas de service d'IA distant, ni d'outil d'action confié aux modèles.

## Installation (Windows)

Prérequis : Python 3.11+ avec Tkinter, Ollama sur chaque ordinateur, un dossier partagé dédié sur un réseau de confiance. Les modèles et voix restent à télécharger séparément.

Sur le poste Catherine :
```powershell
ollama pull qwen3:1.7b
```

Sur le poste Daisy :
```powershell
ollama pull qwen3:8b
```

Copier les fichiers Python du dépôt sur les deux postes. Créer un dossier partagé dédié, accessible en lecture et écriture par les deux comptes autorisés. Ne pas exposer ce dossier sur Internet. Les deux Ollama sont interrogés sur leur propre adresse locale.

Sur Daisy, lancer le worker :
```powershell
python debate_worker.py --share "<chemin-du-dossier-partage>" --model qwen3:8b
```

Sur Catherine, lancer l'interface :
```powershell
python ai_debate.py --share "<chemin-du-dossier-partage>" --model qwen3:1.7b
```

Remplacer les chemins par le dossier partagé accessible depuis chaque poste. Les deux instances peuvent aussi être testées sur un même ordinateur avec un dossier local et les deux modèles.

## Voix optionnelles

Par défaut, la synthèse utilise la voix française Windows Hortense si disponible, sur une sortie physique compatible. L'audio est désactivé au démarrage. Il est possible d'installer Piper SIWIS sur Daisy pour obtenir une voix distincte :

```powershell
python -m venv .voice-venv
.\.voice-venv\Scripts\python.exe -m pip install piper-tts sounddevice
.\.voice-venv\Scripts\python.exe -m piper.download_voices --data-dir voices fr_FR-siwis-medium
```

Le moteur Piper est facultatif. La version actuelle sélectionne une sortie Realtek WASAPI physique ; les autres périphériques peuvent nécessiter une adaptation. Les modèles vocaux et leurs licences ne sont pas inclus dans le dépôt. Consulter les conditions propres à Piper et à la voix téléchargée.

## État expérimental

Un échange réel de quatre interventions a été réalisé entre Qwen3 1.7B et 8B, sans ouverture approbatrice détectée. Un seul essai ne démontre ni une amélioration générale de la qualité, ni une intelligence indépendante. Les petits modèles peuvent répéter des idées, formuler des erreurs ou produire des phrases incomplètes. Le filtre est lexical, pas une validation des faits.

Les réponses et éventuelles synthèses ne sont pas des preuves scientifiques. Ne pas fournir de données privées ou sensibles. La liaison par dossier partagé est destinée à des machines de confiance ; elle n'est pas une API sécurisée pour des clients hostiles. Un calcul déjà lancé peut mettre un peu de temps à s'arrêter.

## Tests

```powershell
python -m unittest -v test_debate_core
```

Projet expérimental de NicoLotte Labs. Les sources sont publiées pour consultation. Les droits de réutilisation et de redistribution restent à définir.
