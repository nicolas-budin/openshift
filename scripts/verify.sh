#!/usr/bin/env bash
#
# verify.sh : compile le projet, lance les tests et produit target/app.jar.
#
# Le même script sert en local et dans le pipeline Tekton (tâche "test") :
# ce qui passe sur ton poste passe dans le pipeline, et inversement.
#
# Utilisation
#   ./scripts/verify.sh              en local, cache Maven dans ~/.m2
#   ./scripts/verify.sh clean        arguments supplémentaires passés à Maven
#   ./scripts/verify.sh -q           mode silencieux
#
# Variables d'environnement optionnelles
#   MAVEN_REPO_LOCAL  dossier du cache des dépendances (défaut : ~/.m2/repository).
#                     Le pipeline le place sur la PVC pour qu'il survive aux runs.
#   MAVEN_USER_HOME   dossier où mvnw télécharge Maven (défaut : ~/.m2).
#                     Lu directement par mvnw, pas par ce script.
#                     Nécessaire dans le pipeline : le HOME du pod n'est pas inscriptible.
#
# Code de sortie
#   0 si la compilation et tous les tests passent, autre chose sinon.
#   Tekton s'en sert pour marquer la tâche en succès ou en échec.

# Arrêter le script dès qu'une erreur survient :
#   -e           une commande qui échoue arrête le script, avec son code d'erreur
#   -u           utiliser une variable non définie est une erreur (évite les fautes de frappe)
#   -o pipefail  dans "a | b", l'échec de "a" n'est pas masqué par le succès de "b"
set -euo pipefail

# Se placer à la racine du projet, d'où que le script soit lancé.
#   $0              le chemin du script, par exemple scripts/verify.sh
#   dirname "$0"    son dossier : scripts
#   /..             le dossier parent : la racine du projet, où sont pom.xml et mvnw
cd "$(dirname "$0")/.."

# Les options de Maven, construites dans un tableau :
#   -B   mode batch : pas de question, pas de barre de progression (logs lisibles en CI)
args=(-B)

# Si MAVEN_REPO_LOCAL est définie, indiquer à Maven où ranger les dépendances.
#   ${MAVEN_REPO_LOCAL:-}  vaut "" si la variable n'existe pas (sinon -u arrêterait le script)
#   -n                     vrai si la chaîne n'est pas vide
if [[ -n "${MAVEN_REPO_LOCAL:-}" ]]; then
  args+=("-Dmaven.repo.local=${MAVEN_REPO_LOCAL}")
fi

# Lancer Maven via le wrapper du projet (il télécharge la bonne version de Maven si besoin).
#   "${args[@]}"  les options ci-dessus, chacune comme un argument séparé
#   "$@"          les arguments donnés au script (clean, -q…)
#   verify        la phase Maven : compile, test, package (app.jar), verify
./mvnw "${args[@]}" "$@" verify
