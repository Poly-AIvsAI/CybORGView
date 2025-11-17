from django.urls import path
from . import views

urlpatterns=[
    path('',views.login,name='login'),
    path('mainPage',views.mainPage,name='mainPage'),
    path('startGame',views.startGame,name='startGame'),
    path('viewPastGames',views.viewPastGames,name='viewPastGames'),
    path('analyzeGame',views.analyzeGame,name='analyzeGame'),
    path('aboutUs',views.aboutUs,name='aboutUs'),
    path('references',views.references,name='references'),
    path('playGame',views.playGame,name='playGame'),
    path('stepView',views.stepView,name='stepView')
]