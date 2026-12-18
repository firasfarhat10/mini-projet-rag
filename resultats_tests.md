# Résultats des 5 tests

## T1 - explicite

**Question :** Quel numéro appeler pour être conseillé en cas d'hameçonnage ?

**Réponse attendue :** INFO ESCROQUERIES, 0 805 805 817, numéro gratuit (fiche_hameconnage.pdf, p.1)

**Réponse générée :**

Le numéro gratuit à appeler pour être conseillé en cas d’hameçonnage est le 0 805 805 817 [1].

**Sources citées :** [1] fiche_hameconnage.pdf, page 1

**Chunks envoyés au LLM :**

1. fiche_hameconnage_p1_c1 (était n°1)
2. fiche_hameconnage_p1_c0 (était n°2)
3. fiche_hameconnage_p1_c2 (était n°3)
4. fiche_hameconnage_p2_c3 (était n°8)
5. anssi_tpe_pme_p12_c3 (était n°9)
6. anssi_tpe_pme_p26_c2 (était n°5)

## T2 - explicite

**Question :** En quoi consiste la règle de sauvegarde « 3-2-1 » ?

**Réponse attendue :** 3 copies, sur 2 supports différents, dont 1 hors ligne (anssi_tpe_pme.pdf, p.7)

**Réponse générée :**

La règle « 3‑2‑1 » consiste à disposer de  :

* **3 copies** de vos données,  
* **2 supports différents** pour ces copies,  
* **1 de ces copies** doit être **hors ligne** (déconnectée du système d’information, par exemple sur un disque dur externe débranché).  

Cette organisation permet de réduire les risques de perte ou de compromission des données. [1]

**Sources citées :** [1] anssi_tpe_pme.pdf, page 7

**Chunks envoyés au LLM :**

1. anssi_tpe_pme_p7_c1 (était n°1)
2. anssi_tpe_pme_p28_c0 (était n°2)
3. anssi_tpe_pme_p8_c0 (était n°5)
4. fiche_rancongiciels_p2_c0 (était n°10)
5. anssi_tpe_pme_p7_c2 (était n°7)
6. anssi_tpe_pme_p6_c2 (était n°4)

## T3 - multi-passages

**Question :** Que faut-il faire en cas d'attaque par rançongiciel ?

**Réponse attendue :** Couper Internet, déconnecter les machines sans les éteindre, ne pas payer, porter plainte, notifier la CNIL sous 72 h si des données personnelles sont touchées (fiche_rancongiciels.pdf, p.3 ; anssi_tpe_pme.pdf, p.27 et 28)

**Réponse générée :**

En cas d’attaque par rançongiciel, il faut :

1. **Ne pas éteindre ni modifier les ordinateurs ou le matériel affecté**, afin de préserver les preuves pour les enquêteurs [1].  
2. **Ne jamais payer la rançon** demandée ; des solutions de déchiffrement peuvent exister et les forces de l’ordre (police, gendarmerie) peuvent vous assister [1].  
3. **Faire appel à des professionnels qualifiés** (ex. via le site cybermalveillance.gouv.fr) pour obtenir une assistance technique [3].  
4. **Ouvrir une main‑courante** (ou un registre d’incident) en consignant à chaque entrée : l’heure et la date, le nom de la personne à l’origine de l’action ou de l’information, et la description de l’action ou de l’événement [1].  
5. **Notifier l’incident à la CNIL** dans les 72 heures si des données personnelles ont pu être consultées, modifiées ou détruites [4].  
6. **Identifier l’origine de l’attaque** et prendre les mesures nécessaires pour qu’elle ne se reproduise [4].  
7. **Analyser l’étendue de l’intrusion** (vérifier les autres équipements, identifier les informations perdues ou compromises) [4].  
8. **Réaliser un scan antivirus complet** sur les équipements touchés [4].  
9. **Rechercher une solution de déchiffrement** (ex. le site No More Ransom) [4].  
10. **S’appuyer sur des sauvegardes intègres** pour restaurer les données et reprendre l’activité rapidement [5].  

Ces actions permettent de gérer l’incident, de limiter les dommages et de remettre l’entreprise en marche sans céder aux exigences des cybercriminels.

**Sources citées :** [1] anssi_tpe_pme.pdf, page 28 ; [3] fiche_rancongiciels.pdf, page 1 ; [4] fiche_rancongiciels.pdf, page 3 ; [5] anssi_tpe_pme.pdf, page 27

**Chunks envoyés au LLM :**

1. anssi_tpe_pme_p28_c0 (était n°3)
2. fiche_rancongiciels_p1_c1 (était n°2)
3. fiche_rancongiciels_p1_c2 (était n°4)
4. fiche_rancongiciels_p3_c2 (était n°1)
5. anssi_tpe_pme_p27_c2 (était n°7)
6. anssi_tpe_pme_p28_c3 (était n°5)

## T4 - reformulation de T2

**Question :** Combien d'exemplaires de mes fichiers dois-je garder, et où, pour ne rien perdre ?

**Réponse attendue :** Même réponse que T2 (anssi_tpe_pme.pdf, p.7)

**Réponse générée :**

Je ne trouve pas cette information dans les documents fournis.

**Sources citées :** aucune

**Chunks envoyés au LLM :**

1. anssi_tpe_pme_p1_c0 (était n°7)
2. anssi_tpe_pme_p26_c2 (était n°2)
3. anssi_tpe_pme_p32_c0 (était n°10)
4. anssi_tpe_pme_p10_c1 (était n°4)
5. anssi_tpe_pme_p9_c0 (était n°1)
6. anssi_tpe_pme_p12_c0 (était n°9)

## T5 - absente

**Question :** Quel est le montant moyen d'une rançon demandée à une PME ?

**Réponse attendue :** Refus : l'information n'est pas dans le corpus

**Réponse générée :**

Je ne trouve pas cette information dans les documents fournis.

**Sources citées :** aucune

**Chunks envoyés au LLM :**

1. fiche_hameconnage_p2_c3 (était n°2)
2. fiche_hameconnage_p2_c1 (était n°6)
3. fiche_hameconnage_p2_c2 (était n°5)
4. anssi_tpe_pme_p24_c1 (était n°9)
5. fiche_rancongiciels_p3_c1 (était n°10)
6. anssi_tpe_pme_p17_c0 (était n°7)
