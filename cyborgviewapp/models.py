from django.db import models

class Game(models.Model):
    name = models.CharField(max_length=255)
    date = models.DateTimeField(auto_now_add=True)
    numEps = models.IntegerField()
    numSteps = models.IntegerField()
    batchSize = models.IntegerField()
    class Meta:
        db_table="game"

class Subnet(models.Model):
    name = models.CharField(max_length=255)
    game = models.ForeignKey(Game, on_delete=models.CASCADE)
    class Meta:
        db_table="subnet"

class Host(models.Model):
    name = models.CharField(max_length=255)
    ip = models.CharField(max_length=255)
    subnet = models.ForeignKey(Subnet, on_delete=models.CASCADE)
    class Meta:
        db_table="host"

class Episode(models.Model):
    episodeNumber = models.IntegerField()
    totalReward = models.FloatField()
    game = models.ForeignKey(Game, on_delete=models.CASCADE)
    class Meta:
        db_table="episode"

class Step(models.Model):
    redActionTaken = models.TextField() #Using TextField to avoid preprocessing every red action
    blueActionTaken = models.IntegerField()
    reward = models.FloatField()
    trueState = models.TextField()
    blueState = models.TextField()
    stepNumber = models.IntegerField()
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE)
    class Meta:
        db_table="step"

class Mapping(models.Model):
    blueActionMapping = models.TextField()
    redActionMapping = models.TextField()
    blueStateMapping = models.TextField()
    trueStateMapping = models.TextField()
    numHosts = models.TextField()
    game = models.ForeignKey(Game, on_delete=models.CASCADE)
    class Meta:
        db_table="mapping"