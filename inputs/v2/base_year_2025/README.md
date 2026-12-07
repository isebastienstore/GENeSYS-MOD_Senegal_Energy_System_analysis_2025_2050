# Calibration et inputs — année de base 2025

| Secteur | Processus | Export régénéré |
|---|---|---|
| Industrie | [Notebook](industrie/calibration_industrie_2025.ipynb) | [Paramètres](industrie/exports/parametres_industrie_2025.xlsx) |
| Transport | [Notebook](transport/calibration_transport_2025.ipynb) | [Paramètres](transport/exports/parametres_transport_2025.xlsx) |
| Électricité | [Notebook](electricite/calibration_electricite_2025.ipynb) | [Paramètres](electricite/exports/parametres_electricite_2025.xlsx) |

Les notebooks utilisent les ressources locales de [donnees_sources.xlsx](sources/donnees_sources.xlsx) et [originaux.zip](sources/originaux.zip). Python avec pandas, numpy, openpyxl et matplotlib permet de les exécuter. Copier l’ensemble du dossier conserve ces dépendances ; aucun téléchargement n’est nécessaire pour les calculs.

Le notebook électrique présente les observations, les allocations estimées et les coefficients techniques utilisés. Les trois notebooks présentent leurs sources, leurs hypothèses techniques et leurs contrôles pour une lecture autonome.

Les notebooks régénèrent leurs classeurs de calibration sectoriels. La construction des inputs de scénarios est hors du périmètre de ce dossier ; le script d’assemblage a été retiré. Les comparaisons utiles de simulation sont conservées dans les notebooks sectoriels.

**Base commune :** 2022 retiré ; années 2025–2050. La demande industrielle 2025 additionne les productions HLI, HMI et HHI par région. Le transport conserve ses services passagers/fret et ses références modales et énergétiques ; ses RBP représentent des services, pas une production d’énergie. Les résiduelles industrie/transport reprennent maintenant le premier calage BAU : 44 couples industriels et 25 couples transport, filtrés par RBP positive en 2025 et majorés de 10 %.

**Production électrique prioritaire :** mêmes cibles SENELEC dans les trois scénarios. Le total thermique est observé ; pétrole/charbon et répartition régionale sont estimés. Power est le solde après usages électriques industriels, transport et budget de pertes, réparti selon les postes sources. Ce solde d’approvisionnement n’est pas une mesure indépendante des ventes finales. Les régions peuvent échanger.

**Pertes conservées :** le code impose actuellement `0,00003/km`, indépendamment d’Excel. Le bilan annuel du réseau estime un minimum, complété par une provision de dispatch de 0,3 % de la production. Les productions Power restent entre 99,5 % et 100 % des références. Les pertes réelles et le bilan seront rapprochés après le run. À l’avenir, les pertes varieront avec les volumes et trajets ; aucun progrès technique du coefficient n’est supposé.

**Résiduelles Power :** hydro 400 MW à MTKK, 200 + 200 MW. Les autres stocks insuffisants sont complétés par des capacités équivalentes avec marge annuelle de 2 %, documentées dans le contrôle ; ce n’est pas un inventaire physique nouvellement validé. Les calendriers relatifs de retrait sont repris ; Kahone est représenté jusque 2040 (extension 2012, durée de vie modèle 31 ans).

**Après 2025 :** industrie 6,5 %/an, passagers 5,5 %, fret 5 % ; Power conserve les facteurs régionaux de progression antérieurs sur le nouvel ancrage. Les hypothèses de scénario sont conservées ; les minima industriels sont recalculés sur les nouvelles demandes. Les autres bornes, parts modales et plafonds carbone ne changent pas.

**Particularités du code :** le slack Excel n’est pas lu ; les minima positifs assurent le calage. Les options hors références ont un maximum annuel `1e-9` en 2025, car zéro est transformé en absence de plafond. Seul le mode 1 des services calibrés est conservé en 2025. Ces restrictions ne ferment pas les options futures.

**L’utilisateur gère l’autorisation de construction dans sa configuration de run. Aucun runner ni code du modèle n’est modifié.** Le premier calage BAU a terminé au statut optimal après crossover ; ses cibles sont reproduites. Les nouveaux inputs contenant les stocks majorés et leur retrait progressif ne sont pas encore résolus.

**Minima industriels après 2025 :** BAU conserve les parts minimales locales de la nouvelle base : charbon via `HHI_BF_BOF` à Dakar/Thiès et pétrole via `HMI_Oil` dans les sept régions. Aucune ancienne borne charbon HLI/HMI ou pétrole HLI n’est reportée. Le minimum vaut `production utile de la technologie en 2025 × demande régionale du niveau de chaleur en année y / demande correspondante en 2025`. Cela donne 45 lignes futures. ID/NZ gardent leurs quotas H₂ à MTKK appliqués aux nouvelles demandes HHI, sans minimum fossile futur. Les bornes de scénario relèvent de la configuration des scénarios .

**Retrait des stocks industrie/transport :** `ResidualCapacity2025 = TotalCapacity2025 × 1,10`, seulement pour les couples région–technologie de référence. Le stock conserve 100/90/60/30/0 % à 0/25/50/75/100 % de la durée de vie, avec interpolation. Exemple de durée de vie de 20 ans : 2025 100 %, 2030 90 %, 2035 60 %, 2040 30 %, 2045 zéro. Les durées plus longues ou plus courtes étirent ou raccourcissent ce profil ; aucune ligne nulle n’est ajoutée. Il s’agit d’une hypothèse de renouvellement, pas d’un inventaire d’âge observé. Les CSV bruts et l’input du calage sont archivés dans les sources communes pour que les notebooks puissent reconstruire les stocks.

**Contrôle électrique du premier calage :** hydro, solaire et éolien reproduisent les volumes SENELEC 2025 ; le thermique est inférieur d’environ 0,39 %. Le contrôle officiel porte sur ces quatre filières ; la ventilation pétrole/charbon reste une reconstruction. Les unités transport des capacités sont natives au modèle, pas des nombres de véhicules. Attention : le calage archivé utilisait un pas de **122**, malgré le dossier nommé `Results_BAU/244`.
