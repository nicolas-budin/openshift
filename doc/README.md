# demo-api

Petite API REST Spring Boot, déployée sur OpenShift Local (CRC). Elle sert à apprendre la chaîne complète : build, déploiement, puis automatisation avec Tekton et Argo CD.

- Java 25, Spring Boot 4.2
- `GET /api/hello?name=Nicolas` renvoie `{"message":"Bonjour, Nicolas !"}` ; sans `name`, la réponse est `Bonjour, le monde !`
- Actuator : `/actuator/health/liveness` et `/actuator/health/readiness`, utilisés par les sondes d'OpenShift

## Sommaire

- [Lancer en local](#lancer-en-local)
- [Construire l'image avec Docker](#construire-limage-avec-docker)
- [Déployer sur OpenShift à la main](#déployer-sur-openshift-à-la-main)
- [Comprendre BuildConfig, Build et ImageStream](#comprendre-buildconfig-build-et-imagestream)
- [Comprendre les Deployments et les ReplicaSets](#comprendre-les-deployments-et-les-replicasets)
- [Les sondes](#les-sondes)
- [Comprendre le stockage : PVC, StorageClass et PV](#comprendre-le-stockage--pvc-storageclass-et-pv)
- [Commandes utiles](#commandes-utiles)

## Lancer en local

```bash
./mvnw spring-boot:run
curl 'localhost:8080/api/hello?name=Nicolas'
curl localhost:8080/actuator/health
```

Tests et jar :

```bash
./mvnw clean verify     # compile, lance les tests, produit target/app.jar
```

## Construire l'image avec Docker

Le `Dockerfile` ne compile pas : il copie `target/app.jar` dans une image Java 25 (JRE). Lance donc Maven avant Docker, sinon le `COPY` échoue faute de jar.

```bash
./mvnw clean verify
docker build -t demo-api:local .
docker run --rm -p 8080:8080 --user 1234567:0 demo-api:local
```

`--user 1234567:0` imite OpenShift, qui lance les conteneurs avec un UID aléatoire, dans le groupe 0.

## Déployer sur OpenShift à la main

`oc` est fourni par CRC : ajoute `~/.crc/bin/oc` à ton `PATH`.

### Première fois

```bash
oc new-project demo-api
oc new-build --name=demo-api --binary --strategy=docker   # la recette : BuildConfig + ImageStream
./mvnw clean verify
oc start-build demo-api --from-dir=. --follow             # un build : l'image arrive dans demo-api:latest
oc apply -f openshift/                                    # Deployment, Service, Route
oc rollout status deployment/demo-api
curl http://$(oc get route demo-api -o jsonpath='{.spec.host}')/api/hello
```

### Nouvelle version

```bash
./mvnw clean verify
oc start-build demo-api --from-dir=. --follow
oc rollout restart deployment/demo-api   # le tag latest ne change pas : il faut recréer le pod
```

### Les fichiers `openshift/`

| Fichier | Rôle |
| --- | --- |
| [`deployment.yaml`](../openshift/deployment.yaml) | le pod : image, port 8080, sondes |
| [`service.yaml`](../openshift/service.yaml) | adresse interne stable vers les pods portant le label `app: demo-api` |
| [`route.yaml`](../openshift/route.yaml) | URL publique `demo-api-demo-api.apps-crc.testing`, qui pointe vers le Service |

## Comprendre BuildConfig, Build et ImageStream

Ces trois objets construisent l'image de `demo-api` dans le cluster et la rangent sous un nom, sans Docker sur le cluster ni registre externe.

### Vue d'ensemble

![oc start-build envoie le dossier ; la BuildConfig crée un Build, qui lance un pod ; le pod pousse l'image dans le registre ; l'ImageStream range son digest sous le tag latest ; le Deployment lit ce tag](images/05-build-vue-ensemble.svg)

Le schéma se lit en suivant les flèches numérotées. Ce qui se passe quand tu lances `oc start-build demo-api --from-dir=.` :

1. **Envoie** : `oc` envoie ton dossier (Dockerfile et `target/app.jar`) au cluster, en demandant d'utiliser la BuildConfig `demo-api`.
2. **Crée** : la BuildConfig, la recette, crée un objet Build, `demo-api-1`, qui représente cette exécution.
3. **Lance** : le Build lance un pod, `demo-api-1-build`. C'est lui qui exécute le Dockerfile, comme `docker build` sur ton Mac.
4. **Pousse** : le pod envoie l'image construite au registre interne, où elle reçoit son digest `sha256:6b4568c1…`. Ensuite, le pod s'arrête.
5. **Tag** : l'ImageStream note que `latest` pointe maintenant sur ce digest.
6. **Lit** : plus tard, quand un pod de ton app démarre, OpenShift regarde ce que désigne `demo-api:latest`, l'image de ton `deployment.yaml`, et télécharge cette image.

La BuildConfig et l'ImageStream existent avant tout ça : elles ont été créées une seule fois, par `oc new-build`.

#### Observer chaque étape

| Étape | Commande |
| --- | --- |
| 2. le Build créé | `oc get builds` |
| 3. le pod de build et ses logs | `oc get pods` puis `oc logs build/demo-api-1` |
| 4 et 5. l'image et son tag | `oc get istag demo-api:latest` |
| 5. l'historique du tag | `oc describe is demo-api` |
| 6. l'image du pod de l'app | `oc get pods -l app=demo-api -o jsonpath='{.items[*].status.containerStatuses[*].imageID}'` |

#### Les trois objets

| Objet | Rôle | Créé par | Combien |
| --- | --- | --- | --- |
| **BuildConfig** | la recette : comment construire, et où ranger le résultat | `oc new-build`, une fois | 1 |
| **Build** | une exécution de la recette | `oc start-build`, à chaque fois | 1 par lancement |
| **ImageStream** | un répertoire de noms (tags) qui pointent vers des images | `oc new-build`, une fois | 1 |

La relation est la même que Pipeline / PipelineRun dans Tekton, ou que Deployment / ReplicaSet : une **définition** stable, et des objets créés à partir d'elle.

### La BuildConfig : la recette

```bash
oc new-build --name=demo-api --binary --strategy=docker
oc get bc demo-api -o yaml
```

Les champs importants de la tienne :

```yaml
spec:
  source:
    type: Binary        # les fichiers viendront de oc start-build --from-dir, pas de Git
  strategy:
    type: Docker        # construire avec le Dockerfile du dossier envoyé
  output:
    to:
      kind: ImageStreamTag
      name: demo-api:latest   # où ranger l'image produite
  runPolicy: Serial     # un build à la fois, dans l'ordre de lancement
  successfulBuildsHistoryLimit: 5   # garde les 5 derniers Builds réussis
  failedBuildsHistoryLimit: 5       # et les 5 derniers en échec
```

Les choix possibles :

- **Source**
  - `Binary` : ton dossier, envoyé à chaque lancement. C'est ton cas.
  - `Git` : le cluster clone un dépôt lui-même. On peut alors déclencher le build par webhook.
- **Stratégie**
  - `Docker` : exécute ton `Dockerfile`. C'est ton cas.
  - `Source` (S2I) : OpenShift choisit une image de build selon le langage, et n'a pas besoin de Dockerfile.

Avec une source `Binary`, rien ne se déclenche tout seul : il n'y a pas de dépôt à surveiller. C'est toi qui lances chaque build.

### Le Build : une exécution

```bash
oc start-build demo-api --from-dir=. --follow
```

1. `oc` envoie ton dossier au cluster, filtré par `.dockerignore`.
2. La BuildConfig crée un objet **Build**, numéroté : `demo-api-1`, `demo-api-2`, etc. Il contient une copie de la recette au moment du lancement.
3. Le Build lance un **pod**, `demo-api-1-build`. Ce pod télécharge `eclipse-temurin:25-jre`, exécute le Dockerfile, puis pousse l'image dans le registre interne.
4. Le pod s'arrête en `Completed`. Il reste là, pour que tu puisses relire ses logs.

#### Ses états

![Un Build passe par New, Pending et Running, puis finit en Complete, Failed ou Cancelled](images/06-build-etats.svg)

En cas d'échec, `oc logs build/demo-api-N` montre la sortie du Dockerfile, et `oc describe build demo-api-N` donne la raison. Cas fréquent : `target/app.jar` est absent, parce que `./mvnw verify` n'a pas été lancé avant.

### L'ImageStream : des noms, pas des images

L'ImageStream ne contient pas l'image. Les couches sont stockées dans le **registre interne**. L'ImageStream garde seulement des **tags**, qui pointent chacun vers un **digest** (`sha256:...`), l'identifiant unique et immuable d'une image.

```bash
oc get is demo-api                 # la liste des tags
oc describe is demo-api            # l'historique de chaque tag
oc get istag demo-api:latest       # l'image vers laquelle pointe ce tag
```

Aujourd'hui :

```text
latest
  * image-registry.openshift-image-registry.svc:5000/demo-api/demo-api@sha256:6b4568c1e960...
```

L'ImageStream a été créée vide par `oc new-build`. Le tag `latest` n'est apparu qu'à la fin du build `demo-api-1`.

#### Un nouveau build déplace le tag, pas le pod

![oc new-build crée l'ImageStream vide ; chaque build déplace le tag latest vers un nouveau digest ; le pod garde l'ancien jusqu'à un rollout restart](images/07-imagestream-historique.svg)

0. `oc new-build` crée la recette et l'ImageStream, **vide** : aucun tag, aucune image. Il n'y a encore rien à déployer.
1. Le build 1 pousse l'image `6b4568c1…`, et `latest` pointe dessus. Après `oc apply -f openshift/`, le pod tourne avec.
2. Le build 2 pousse une nouvelle image, et `latest` se déplace dessus. L'ancien digest reste dans l'historique du tag. **Le pod, lui, garde l'ancienne image** : il a été démarré avec, et le Deployment n'a pas changé, puisqu'il dit toujours `demo-api:latest`.
3. `oc rollout restart deployment/demo-api` recrée le pod, qui télécharge l'image désignée **maintenant** par `latest`.

Pour savoir quelle image tourne vraiment, compare le digest du pod au haut de l'historique :

```bash
oc get pods -l app=demo-api -o jsonpath='{.items[*].status.containerStatuses[*].imageID}'; echo
oc describe is demo-api
```

Deux façons d'éviter ce décalage, qu'on verra plus tard :

- **Un tag unique par version**, par exemple le SHA du commit, au lieu de `latest`. Changer de version modifie alors le Deployment, qui lance lui-même une mise à jour. C'est ce que fera le pipeline Tekton.
- **Un déclencheur d'image** : l'annotation `image.openshift.io/triggers` sur le Deployment demande à OpenShift de le mettre à jour quand le tag bouge. C'est ce qu'utilise `spring_ms`.

#### Les tags sont juste des noms

On peut poser un autre nom sur une image existante, sans rien reconstruire :

```bash
oc tag demo-api:latest demo-api:1.0.0
oc get is demo-api      # TAGS : 1.0.0,latest, qui pointent vers le même digest
```

`demo-api:1.0.0` ne bougera plus, même après de nouveaux builds. C'est une façon simple de garder une version, et de revenir dessus.

#### Les deux adresses du registre

`oc get is` affiche deux adresses pour la même image :

| Adresse | Pour qui |
| --- | --- |
| `image-registry.openshift-image-registry.svc:5000/demo-api/demo-api` | les pods, depuis l'intérieur du cluster. C'est celle de ton `deployment.yaml` |
| `default-route-openshift-image-registry.apps-crc.testing/demo-api/demo-api` | l'extérieur, comme ton Mac, via une Route. Il faut un `docker login` avec un jeton `oc` |

## Comprendre les Deployments et les ReplicaSets

![Le Deployment crée un ReplicaSet, qui maintient le pod ; le Service envoie le trafic aux pods prêts](images/01-vue-ensemble.svg)

Chaque objet a un seul rôle :

- **Deployment** : c'est toi qui l'écris. Il dit combien de pods tu veux, et avec quel modèle (image, ports, sondes).
- **ReplicaSet** : il est créé par le Deployment, un par version du modèle de pod. Son nom est un hash du modèle : le même modèle donne toujours le même nom. Tu n'en crées jamais à la main.
- **Pod** : il est maintenu par le ReplicaSet, qui garde le nombre voulu de pods identiques. S'il en manque un, il le recrée.
- **Service** : il envoie le trafic aux pods qui portent son label **et** qui sont prêts.

Le nom d'un pod se lit de gauche à droite : `demo-api-5d87c49ddc-tkjzb` = Deployment `demo-api`, ReplicaSet `5d87c49ddc`, suffixe propre au pod `tkjzb`.

### Une mise à jour (`oc apply` avec un modèle de pod modifié)

![Mise à jour réussie en quatre étapes](images/02-mise-a-jour.svg)

1. Le modèle de pod a changé, donc le Deployment crée un **nouveau ReplicaSet**, qui lance un pod.
2. Ce pod démarre (`0/1`). Tant que sa readiness ne répond pas, il ne reçoit pas de trafic : l'ancien pod sert toujours.
3. Dès que le nouveau pod est prêt (`1/1`), le Deployment passe l'ancien ReplicaSet à **0 voulu**, et son pod s'arrête.
4. L'ancien ReplicaSet reste, vide : c'est l'historique qu'utilise `oc rollout undo`. Le Deployment en garde 10 (`revisionHistoryLimit`).

Ce passage progressif vient de la stratégie par défaut, `RollingUpdate` :

- `maxSurge: 25%` : avec 1 replica, cela s'arrondit à **1**. Un pod en plus est permis pendant la mise à jour.
- `maxUnavailable: 25%` : avec 1 replica, cela s'arrondit à **0**. L'ancien pod ne peut pas être arrêté avant que le nouveau soit prêt.

### Quand la readiness échoue

C'est l'expérience faite avec une readiness sur `/actuator/health/nexistepas`, avec les vrais noms du projet.

![Sonde readiness cassée : le nouveau pod n'est jamais prêt, l'ancien continue de servir](images/03-sonde-cassee.svg)

- Le nouveau pod répond `404` à sa readiness : il reste à `0/1`.
- Avec `maxUnavailable` à 0, l'ancien pod n'est pas arrêté. Le déploiement est **bloqué**, mais l'app répond toujours.
- `oc rollout status` attend, puis échoue au bout de 10 minutes (`progressDeadlineSeconds`). Rien ne se répare tout seul.
- Après correction du fichier et `oc apply`, le modèle redevient celui de `5d87c49ddc` : le Deployment **réutilise ce ReplicaSet**, au lieu d'en créer un nouveau, et met `55bbcd565` à 0.

`oc describe pod <nom>` montre la cause dans les Events : `Readiness probe failed: HTTP probe failed with statuscode: 404`.

### Quand un pod disparaît

![Pod supprimé : le ReplicaSet en recrée un, sans intervention du Deployment](images/04-pod-supprime.svg)

Le modèle n'a pas changé : le Deployment n'intervient pas. Le ReplicaSet voit 0 pod sur 1 voulu et en crée un autre, identique, avec un nouveau suffixe. C'est aussi ce qui se passe quand un pod plante ou quand le nœud redémarre.

## Les sondes

| Sonde | Question | En cas d'échec |
| --- | --- | --- |
| `readinessProbe` | peut-il recevoir du trafic ? | retiré du Service, pas de redémarrage |
| `livenessProbe` | est-il encore vivant ? | conteneur redémarré |

Il faut 3 échecs de suite pour qu'une sonde soit considérée en échec (`failureThreshold`). La liveness attend 30 s (`initialDelaySeconds`) : sans ce délai, elle pourrait tuer Spring pendant son démarrage.

Avec une readiness, `oc rollout status` ne rend la main que lorsque l'app répond vraiment.

## Comprendre le stockage : PVC, StorageClass et PV

Les tâches du pipeline tournent chacune dans leur propre pod. Pour se passer le code cloné et le jar, elles partagent un disque : la PVC `pipeline-source`, décrite dans [`tekton/workspace-pvc.yaml`](../tekton/workspace-pvc.yaml).

![Tu crées la PVC ; un pod la monte ; la StorageClass par défaut fabrique un PV, lié à la PVC ; le PV est un dossier sur la VM CRC](images/08-stockage-pvc-pv.svg)

### Les trois objets

| Objet | Rôle | Qui s'en occupe | Portée |
| --- | --- | --- | --- |
| PVC (*PersistentVolumeClaim*) | la demande : une taille, un mode d'accès | toi | un namespace |
| StorageClass | le fournisseur : sait fabriquer des disques, et fixe les règles | l'administrateur | tout le cluster |
| PV (*PersistentVolume*) | le disque réservé pour une PVC | automatique | tout le cluster |

Le pod ne connaît que la PVC, jamais le PV. La même PVC fonctionnerait sur un autre cluster, avec un autre stockage : seule la StorageClass changerait.

### La StorageClass de CRC

| Réglage | Valeur | Conséquence |
| --- | --- | --- |
| `(default)` | oui | utilisée quand la PVC ne nomme pas de StorageClass, comme la nôtre |
| `PROVISIONER` | `kubevirt.io.hostpath-provisioner` | le disque est un dossier sur la VM CRC ; la taille affichée est l'espace libre de la VM (99Gi), pas la demande |
| `VOLUMEBINDINGMODE` | `WaitForFirstConsumer` | la PVC reste en `Pending` jusqu'au premier pod qui l'utilise |
| `RECLAIMPOLICY` | `Retain` | supprimer la PVC garde le PV, en `Released`, avec ses données |

À cause de `Retain`, le pipeline réutilise une seule PVC fixe. Une nouvelle PVC à chaque run laisserait un disque orphelin derrière chaque run.

## Commandes utiles

### Builds et images

| Commande | Ce qu'elle montre ou fait |
| --- | --- |
| `oc new-build --name=demo-api --binary --strategy=docker` | crée la BuildConfig et l'ImageStream |
| `oc start-build demo-api --from-dir=. --follow` | lance un build et suit ses logs |
| `oc get bc,builds,is` | la recette, les exécutions, les tags |
| `oc logs build/demo-api-1` | les logs d'un build, même terminé |
| `oc describe build demo-api-1` | le détail : durée, digest produit, raison d'un échec |
| `oc cancel-build demo-api-2` | arrête un build en cours |
| `oc describe is demo-api` | l'historique des digests de chaque tag |
| `oc tag demo-api:latest demo-api:1.0.0` | ajoute un tag sur une image existante |
| `oc get istag demo-api:latest` | l'image vers laquelle pointe le tag `latest` |

### Deployments et pods

| Commande | Ce qu'elle montre ou fait |
| --- | --- |
| `oc get deploy,rs,pods` | les trois niveaux, avec le nombre voulu et le nombre prêt |
| `oc get pods -w` | les changements d'état en direct (`Ctrl+C` pour quitter) |
| `oc describe pod <nom>` | le détail d'un pod, et ses Events (échecs de sonde, image introuvable) |
| `oc rollout status deployment/demo-api` | attend la fin d'un déploiement ; code de retour non nul en cas d'échec |
| `oc rollout history deployment/demo-api` | les versions gardées, une par ReplicaSet |
| `oc rollout undo deployment/demo-api` | revient à la version précédente |

### Stockage

| Commande | Ce qu'elle montre ou fait |
| --- | --- |
| `oc get pvc` | les demandes du namespace, leur état (`Pending`, `Bound`) et leur PV |
| `oc get pv` | tous les disques du cluster, et la PVC à laquelle chacun est lié |
| `oc get storageclass` | les fournisseurs de disques ; `(default)` marque celui par défaut |
| `oc describe pvc pipeline-source` | le détail d'une PVC, et ses Events (attente d'un pod, erreur de création) |

Les schémas de ce README sont générés par [`generer_schemas.py`](generer_schemas.py), depuis la racine du projet : `python3 doc/generer_schemas.py doc/images`.
