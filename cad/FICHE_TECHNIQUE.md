# Station météo locale : fiche technique du boîtier 3D

**Concept retenu : abri anti-rayonnement à 6 lamelles sur bras déporté, électronique dans un boîtier séparé.**
Ce concept reprend l'image 2 (« Architecture B : station modulaire séparée »).

![Assemblage](apercus/01_vue_3D_assemblage.png)

## 1. Pourquoi ce design (comparaison des 3 propositions)

| Critère | Image 1 : abri conique collé au boîtier (CATIA) | **Image 2 : abri à lamelles sur bras déporté** | Image 3 : boîte à fentes |
|---|---|---|---|
| Soleil direct sur le DHT22 | faible | **très faible** (lamelles qui se recouvrent, en PETG blanc) | **élevé** : les fentes du dessus laissent passer le soleil |
| Chaleur de l'ESP32 (Wi-Fi ≈ 0,5 W) | **forte** : l'abri est posé sur le boîtier | **nulle** : boîtier 25 cm plus loin et plus bas | forte (même volume) |
| Chaleur du mât (rayonnement) | moyenne | **faible** (axe de l'abri à 306 mm du mât) | moyenne |
| Ventilation naturelle autour du capteur | moyenne | **bonne** (6 ouvertures de 8 à 14 mm sur 360°) | faible |
| Pluie sur les capteurs | bonne | **bonne** (lamelles en pente vers l'extérieur) | moyenne |
| Mesure de la pluie et de la lumière | non prévue | **plaque inclinée à 30° + LDR au sommet** | non prévue |
| Impression 3D sans support | difficile (cônes creux) | **oui, toutes les pièces** | oui |

Pour la température et l'humidité, l'erreur la plus courante d'une station amateur est un biais de +1 à +3 °C au soleil. Ce biais vient du rayonnement solaire et de la chaleur de l'électronique. Le concept 2 traite ces deux causes : c'est le principe des abris multi-plaques des stations professionnelles. L'image 3 est un boîtier pour électronique, pas un abri de mesure.

## 2. Placement des capteurs

| Capteur | Emplacement | Raison |
|---|---|---|
| DHT22 (T, HR) | dans l'abri, sur le support vertical (face +Y), à mi-hauteur (≈ 60 mm au-dessus de la base) | à l'ombre, ventilé, loin de toute source de chaleur |
| BMP280 (pression, T) | dans l'abri, sur l'autre face du support (face −Y) | à l'abri de la pluie et ventilé. Sa température sert de 2ᵉ mesure de contrôle |
| LDR | au centre du chapeau (trou Ø5,2 + cuvette Ø9 pour le silicone transparent) | point le plus haut, aucune ombre du mât ou du bras |
| Plaque de pluie FC-37 | sur le bras, inclinée à 30° vers le côté (perpendiculaire au bras) | l'eau s'écoule (sinon la plaque reste « mouillée » après la pluie), pas d'éclaboussures de l'abri |
| Module LM393, ESP32, PCB, batterie | boîtier séparé, sous le bras, contre le mât | ni chaleur ni ombre sur les mesures, câbles qui sortent par le bas (goutte d'eau) |

Orientation sur site : le bras pointe vers le **sud** (hémisphère nord). Ainsi, l'ombre du mât ne tombe ni sur l'abri, ni sur la LDR, ni sur la plaque de pluie. Hauteur conseillée de l'abri : 1,5 à 2 m au-dessus d'une surface naturelle (herbe ou terre, pas de béton).

## 3. Cotes principales (mm)

![Plan coté](apercus/03_plan_cote_face.png)

| Élément | Cote |
|---|---|
| Lamelles | Ø120 ext. / Ø64 int., épaisseur 2 au bord → 8 au centre (pente du dessus ≈ 12°), dessous plat |
| Pas entre lamelles | 16 (ouverture d'air 14 au bord, 8 au centre) |
| Nombre de lamelles | 6 + chapeau + base |
| Chapeau | Ø130, épaisseur 3 au bord, pente 10°, trou LDR Ø5,2 |
| Hauteur totale de l'abri | 126,5 |
| Tiges | 3 tiges M4 à R46, à 120°, entretoises Ø10 intégrées |
| Chambre des capteurs | Ø64 × ≈ 107 de haut |
| Support des capteurs | plaque 34 × 4 × 70, trous M3 à 44 et 66 mm, fentes pour colliers 2 × 4 |
| Bras | profil en T 200 × 30 (semelle 5, âme 6 × 20), platine 76 × 55 × 6 |
| Distance entre l'axe du mât (Ø40) et l'axe de l'abri | 306 |
| Support de mât | 180 × 76 × 40, V à 90° de 22 de profondeur (mâts **Ø25 à Ø60**), 2 tunnels 14 × 5 pour colliers |
| Boîtier électronique | intérieur 100 × 120 × 40, extérieur 105 × 125 × 43,5, parois 2,5, fond 3,5 |
| PCB prévu (contrainte pour Aya) | **60 × 80, 4 trous M3 à entraxe 53 × 73**, entretoises de 10, composants ≤ 25 de haut |
| Presse-étoupes | 2 × PG7 (Ø12,5) en face inférieure + évent Ø3 |
| Support de pluie | inclinaison 30°, logement 41,2 × 55,2 × 2 pour une plaque de 40 × 54 |
| Vis M5 | entraxe horizontal 58, écrous noyés dans le support de mât |

Tous ces paramètres sont regroupés en haut de `generer_pieces.py`. Il suffit d'en changer un et de relancer le script pour régénérer toutes les pièces.

## 4. Fichiers à imprimer, dossier `../impression-3d/` (déjà orientés, face plane sur le plateau, aucun support)

| Fichier | Qté | Encombrement (mm) | Remarques |
|---|---|---|---|
| `01_chapeau_LDR.stl` | 1 | 130 × 130 × 14 | **blanc** |
| `02_lamelle_x6.stl` | **6** | 120 × 120 × 16 | **blanc** ; on peut en imprimer 2 ou 3 par plateau |
| `03_base_abri.stl` | 1 | 160 × 120 × 16 | blanc |
| `04_support_capteurs.stl` | 1 | 34 × 14 × 74 | |
| `05_bras_200mm.stl` | 1 | 200 × 76 × 55 | semelle sur le plateau |
| `06_support_mat.stl` | 1 | 180 × 76 × 40 | remplissage 15 % (pièce massive) |
| `07_support_pluie.stl` | 1 | 90 × 63 × 49 | |
| `08_boitier.stl` | 1 | 125 × 105 × 44 | fond sur le plateau |
| `09_couvercle.stl` | 1 | 125 × 105 × 9 | face extérieure sur le plateau |
| `00_assemblage_VISUEL.stl` | à ne pas imprimer | 391 × 130 × 500 | pour Tinkercad et la présentation (le mât est inclus) |

Toutes les pièces tiennent sur un plateau de 220 × 220 mm (Ender 3, Prusa MK3/MK4, Bambu A1…).

**Réglages conseillés en PETG :** buse 0,4 mm, couches de 0,2 mm, 3 périmètres, 4 couches pleines dessus et dessous, remplissage gyroïde à 20 % (15 % pour le support de mât), buse à 235 °C, plateau à 80 °C, ventilateur à 30-50 %.
**Couleur : les lamelles, le chapeau et la base doivent être en blanc.** Une couleur foncée chauffe au soleil et fausse la température.
Estimation : environ 0,6 kg de PETG au total (une bobine de 1 kg suffit) et 35 à 45 h d'impression.
Ordre conseillé : base et 1 lamelle d'abord (pour tester l'ajustement avec les tiges M4), puis les 5 autres lamelles, le chapeau, et enfin le reste.

## 5. Importer dans Tinkercad

1. Tinkercad → *Créer → Conception 3D* → bouton **Importer** (en haut à droite).
2. Choisir le fichier `.stl`, garder les **unités en mm** et l'**échelle à 100 %** → *Importer*.
3. Pour la présentation, importer `00_assemblage_VISUEL.stl` : il montre la station entière avec le mât.
4. Pour imprimer : sélectionner la pièce → *Exporter → .STL*, ou passer directement les fichiers d'origine au trancheur (Cura, PrusaSlicer, Bambu Studio). Ils sont déjà orientés.
5. On peut ajouter un texte gravé (ex. « METEO-01 ») avec la forme *Texte* réglée en *Perçage*, puis *Regrouper*.

> Une pièce STL importée dans Tinkercad devient un bloc unique : on peut lui ajouter ou lui retirer des formes, mais pas modifier une cote existante. Pour changer une cote (diamètre, pas, taille du boîtier…), modifier le paramètre dans `generer_pieces.py`, relancer le script, puis réimporter.

## 6. Quincaillerie à acheter

| Article | Qté |
|---|---|
| Tige filetée M4 inox, coupée à **135 mm** | 3 |
| Écrous M4 + rondelles M4 | 3 + 6 |
| Écrous borgnes M4 (dessus du chapeau) | 3 |
| Vis M5 × 50 + écrous M5 (platine du bras → support de mât) | 4 + 4 |
| Vis M5 × 45 + écrous M5 (boîtier → support de mât) | 4 + 4 |
| Vis M5 × 20 + écrous M5 (base de l'abri et support de pluie → bras) | 4 + 4 |
| Vis M3 × 10 autotaraudeuses (support capteurs, PCB, couvercle) | 10 |
| Vis M3 × 8 + **rondelles larges M3** (maintien de la plaque de pluie) | 4 + 4 |
| Colliers inox à vis sans fin, plage 70-90 mm, bande ≤ 12 mm (fixation au mât) | 2 |
| Presse-étoupes PG7 (câbles de 3 à 6,5 mm) | 2 |
| Colliers plastiques anti-UV 2,5 mm | 10 |
| Silicone neutre transparent (LDR, joint du couvercle) | 1 |
| Joint mousse adhésif 3 × 2 mm (tour du couvercle, en option) | 1 m |

## 7. Assemblage

1. Visser le support des capteurs sur la traverse de la base (2 × M3). Fixer le DHT22 (vis M3 à 66 mm) sur une face et le BMP280 (vis M3 à 44 mm) sur l'autre, et tenir les câbles avec des colliers passés dans les fentes.
2. Passer les 3 tiges M4 dans la base (écrou + rondelle dessous), puis empiler les 6 lamelles sur les entretoises.
3. Coller la LDR dans le chapeau, tête affleurante, avec du silicone transparent dans la cuvette. Faire descendre les pattes dans la chambre. Poser le chapeau et serrer les écrous borgnes **sans écraser** les lamelles.
4. Fixer le support de mât avec 2 colliers inox passés dans les tunnels. Fixer la platine du bras (4 × M5, écrous noyés à l'arrière), puis le boîtier dessous (4 × M5).
5. Boulonner la base de l'abri au bout du bras (trous à x = 170 et 190 mm) et le support de pluie au milieu (x = 52 et 128 mm), côté incliné vers l'extérieur.
6. Faire passer les câbles le long du bras (colliers dans les fentes à x = 25 et 150), puis vers le bas, avec une **boucle de goutte** avant les presse-étoupes.

## 8. Validation prévue (semaine de mise au point)

| Test | Comment | Critère |
|---|---|---|
| Ajustement | imprimer d'abord la base et 1 lamelle, monter avec les tiges M4 | les lamelles s'empilent sans jeu ni forçage |
| Collisions | vérifiées en CAO : **0 mm³ d'interférence** entre les pièces en position de service | ✔ (vérifié par le script) |
| Effet de l'abri | DHT22 dans l'abri / DHT22 nu au soleil / thermomètre de référence à l'ombre, sur 2 jours | écart abri−référence < 0,5 °C à midi |
| Chaleur du boîtier | comparer la T du BMP280 (abri) à celle d'un capteur collé au boîtier | aucune corrélation avec les périodes d'émission Wi-Fi |
| Étanchéité | 10 min sous un arrosoir, puis inspection | boîtier sec, plaque de pluie qui sèche en moins de 30 min |
| Temps de réponse | passage intérieur → extérieur | constante de temps du DHT22 dans l'abri < 5 min |

> Il s'agit d'une conception préliminaire : à faire vérifier par l'encadrant avant la fabrication. **Mesurer vos composants réels** (pied à coulisse) avant l'impression. Les cotes du DHT22, du BMP280, de la FC-37 et de l'ESP32 DevKit V1 varient d'un fabricant à l'autre.
