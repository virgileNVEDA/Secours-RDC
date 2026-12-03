from django.urls import path
from . import views, api_views, formation_views, jeu_views

urlpatterns = [
    path("langue/", views.changer_langue, name="changer_langue"),
    path("", views.home, name="home"),
    path("formation/", formation_views.formation, name="formation"),
    path("formation/demonstration/", formation_views.demonstration, name="demonstration"),
    path("formation/apercu/niveau/<int:pk>/", formation_views.apercu_niveau, name="apercu_niveau"),
    path("formation/apercu/etape/<int:pk>/", formation_views.apercu_etape, name="apercu_etape"),
    path("formation/media/image/<str:type_objet>/<int:pk>/", formation_views.illustration, name="formation_image"),
    path("formation/media/video/<int:pk>/", formation_views.video, name="formation_video"),
# MODIFICATION DE VIRGILE — route sécurisée des ressources complémentaires.
    path("formation/media/ressource/<int:pk>/", formation_views.ressource, name="formation_ressource"),
    path("formation/media/fichier/<path:name>", formation_views.fichier_prive, name="formation_fichier"),
    path("formation/niveau/<int:pk>/", formation_views.niveau, name="niveau"),
    path("formation/etape/<int:pk>/", formation_views.etape, name="etape"),
    path("formation/etape/<int:pk>/pdf/", formation_views.pdf_lecon, name="pdf_lecon"),
    path("chat/", views.chat, name="chat"),
    path("salubrite/", views.salubrite, name="salubrite"),
    path("jeu/", jeu_views.jeu, name="jeu"),
    path("jeu/chrono/", jeu_views.lancement, {'mode':'chrono'}, name="jeu_chrono"),
    path("jeu/quiz/<int:pk>/", jeu_views.lancement, {'mode':'quiz'}, name="jeu_quiz"),
    path("jeu/scenario/<int:pk>/", jeu_views.lancement, {'mode':'scenario'}, name="jeu_scenario"),
    path("jeu/scenario/<int:pk>/apercu/", jeu_views.lancement, {'mode':'scenario','apercu':True}, name="apercu_scenario"),
    path("jeu/partie/<uuid:pk>/", jeu_views.partie, name="partie_jeu"),
    path("installation/", views.installation, name="installation"),
    path("api/ask/", api_views.api_ask, name="api_ask"),
    path("api/score-jeu/", api_views.api_score_jeu, name="api_score_jeu"),
    path("api/challenge/", api_views.api_challenge, name="api_challenge"),
    path("api/structures/", api_views.api_structures, name="api_structures"),
]
