# dashboard

Page Streamlit **« Prévisions IA »** (`previsions_ia.py`, tâche A7) :
- dernière prévision à +1, +2 et +3 h ;
- courbe prévision/réel, avec MAE et RMSE en direct ;
- métriques du jeu de test et gain par rapport à la persistance.

Elle s'ajoute à l'application multipage d'Aya : `installer_services.sh` crée le lien `station-meteo-aya/dashboard/pages/previsions_ia.py`. Pour la tester seule : `streamlit run previsions_ia.py`.
