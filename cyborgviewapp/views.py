from django.shortcuts import render
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.urls import reverse
import sys
import os
from cyborgviewapp.models import Game, Subnet, Host, Episode, Step, Mapping
import time
import threading
import json
import pickle, base64 #Importing base64 to encode/decode stateTracker object
from copy import deepcopy

import Agents.ppo as PPO
import Agents.dqn as DQN

#Just welcome page since no user credentials
def login(request):
    return render(request,'cyborgviewapp/login.html', {})
#Main page where user can navigate
def mainPage(request, message=f""):
    if "message" in request.GET: message=request.GET["message"]
    return render(request,'cyborgviewapp/mainPage.html', {"message":message})

#Start game page where user can enter hyper parameters for the game
#These hyper parameters are passed to playgame (using javascript fetch) to actually instantiate object and run
def startGame(request):
    #If there's nothing being passed, return prompt to play a round
    if not request.POST:
        return render(request,'cyborgviewapp/startGame.html', {})
    else:
        gameName,numEpisodes,numSteps,batchSize,agentType=request.POST['gameName'],request.POST['numEpisodes'],\
            request.POST['numSteps'],request.POST['batchSize'],request.POST['agentType']
        return render(request,'cyborgviewapp/loadingTemplate.html', {"gameName":gameName,
                                                              "numEpisodes":numEpisodes,"numSteps":numSteps,"batchSize":batchSize,"agentType":agentType})
#Where game is actually played. Returns back to main once game's done (then can be analyzed)
def playGame(request):
    gameName=request.POST['gameName']
    numEpisodes=request.POST['numEpisodes']
    numSteps=request.POST['numSteps']
    batchSize=request.POST['batchSize']
    print("POST DATA: ", request.POST)
    agentType=request.POST['agentType']
    #Casting parameters to int since passes as string (via POST)
    #If agent is DQN then play game with DQN agent
    if agentType=="DQN":
        game:DQN.PlayGame = DQN.PlayGame(numEps=int(numEpisodes),numSteps=int(numSteps),batchSize=int(batchSize),saveToDB=True)
    #Otherwise if PPO then play game with PPO agent
    else:
        game:PPO.PlayGame = PPO.PlayGame(numEps=int(numEpisodes),numSteps=int(numSteps),batchSize=int(batchSize),saveToDB=True)
    #Get the hosts, IPs, subnets and mappings to add to the database
    hostNames,hostIps,hostSubnets=game.env.getHosts()
    subnets=game.env.getSubnets()
    blueActionMapping=[str(action) for action in game.env.possibleActions]
    redActionMapping=game.env.getActionMapping('Red')
    blueStateMapping=game.env.getStateMapping('Blue')
    trueStateMapping=game.env.getStateMapping('True')
    #Add the game, subnet and hosts to database
    gameInfo=Game(name=gameName,numEps=numEpisodes,numSteps=numSteps,batchSize=batchSize)
    gameInfo.save()
    for subnet in subnets:
        Subnet(name=subnet,game=gameInfo).save()
    for hostIndex in range(0,len(hostNames)):
        #Get corresponding subnet with host (foreign key relationship)
        subnet=Subnet.objects.get(game=gameInfo,name=hostSubnets[hostIndex])
        Host(name=hostNames[hostIndex],ip=hostIps[hostIndex],subnet=subnet).save()
    #Add mappings to database. Storing as list for convenience instead of other table with foreign key relation (convenience)
    print("BLUE STATE MAPPING: ",blueStateMapping)
    Mapping(blueActionMapping=json.dumps(blueActionMapping),redActionMapping=json.dumps(redActionMapping),
            blueStateMapping=json.dumps(blueStateMapping),trueStateMapping=json.dumps(trueStateMapping),
            numHosts=len(hostNames),game=gameInfo).save()
    #Run through game and collect all data
    stepData,rewardHistory=game.playRound()
    #Add episodes and steps to database
    for epIndex in range(0,len(stepData)):
        #Create episode for the gameInformation
        episode=Episode.objects.create(game=gameInfo,episodeNumber=epIndex+1,totalReward=rewardHistory[epIndex])
        #Create step object for each step in the episode
        steps=[
            Step(episode=episode,redActionTaken=stepData[epIndex][0][stepIndex],blueActionTaken=stepData[epIndex][1][stepIndex],
                 reward=stepData[epIndex][2][stepIndex],trueState=stepData[epIndex][3][stepIndex],
                 blueState=stepData[epIndex][4][stepIndex],stepNumber=stepData[epIndex][5][stepIndex]) 
                 for stepIndex in range(0,len(stepData[epIndex][0]))
        ]
        #Bulk create the steps from list (more efficient than going through each step & adding individually)
        Step.objects.bulk_create(steps)
    #Redirect to main page with message that game has finished and results stored in DB

    redirectURL=reverse("mainPage")
    fqdn = request.build_absolute_uri(f"{redirectURL}?message=Game has finished! Please select Analyze to analyze results")
    return JsonResponse({"redirect_url": fqdn})

#Custom class to keep track of state
class StateTracker:
    def __init__(self,hosts,subnets,blueActionMapping,blueStateMapping,trueStateMapping,episodes,steps, gameID, gameName):
        #Have list of "true state" and "blue state" hosts since could have different attributes
        self.blueStateHosts=hosts
        #Create deep copy so that true state hosts can have different attributes than blueState hosts
        self.trueStateHosts=[deepcopy(host) for host in hosts]
        #Create attributes for game state
        self.hosts=hosts
        self.subnets=subnets
        self.hostPerSubnetCounter=-1
        self.blueActionMapping=blueActionMapping
        self.blueStateMapping=blueStateMapping
        self.trueStateMapping=trueStateMapping
        self.episodes=episodes
        self.steps=steps
        self.gameID=gameID
        self.lastBlueAction=None
        self.lastRedAction=None
        self.nextBlueAction=None
        self.nextRedAction=None
        self.stepReward=0.0
        self.gameName=gameName
        self.actionReturnNumber=1 #Episode number for return actions (for graphs that depend on episode #)
        self.modifyStates(episodeNumber=1,stepNumber=1) #Get initial state (episode 1, step 1)
    #Returns blue hosts for subnet (counter is sequential)
    #Doing it like this since can't pass parameters to DJANGO templates and can't pass indices to lists in django templates
    def returnBlueHosts(self):
        #If counter is at end of list, reset to beginning
        if self.hostPerSubnetCounter==len(self.blueHostsPerSubnet)-1:self.hostPerSubnetCounter=-1
        self.hostPerSubnetCounter+=1
        return self.blueHostsPerSubnet[self.hostPerSubnetCounter]
    #Same as above, but for true state hosts
    def returnTrueHosts(self):
        #If counter is at end of list, reset to beginning
        if self.hostPerSubnetCounter==len(self.trueHostsPerSubnet)-1:self.hostPerSubnetCounter=-1
        self.hostPerSubnetCounter+=1
        return self.trueHostsPerSubnet[self.hostPerSubnetCounter]
    #Return episodes with corresponding rewards for graphing purposes
    def returnEpisodeRewards(self):
        return [episode.totalReward for episode in self.episodes]
    #Return blue actions across an episode (self.actionReturnNumber is set in view then called to decide which episode)
    def returnBlueActions(self):
        steps=self.steps.filter(episode__episodeNumber=self.actionReturnNumber, episode__game__id=self.gameID)
        return json.dumps([self.blueActionMapping[step.blueActionTaken] for step in steps])
    #Return red actions across an episode
    def returnRedActions(self, episodeNumber):
        steps=self.steps.filter(episode__episodeNumber=episodeNumber, episode__game__id=self.gameID)
        return [step.redActionTaken for step in steps]
    
    #Method to modify the blue and true states based on episode and step number
    def modifyStates(self,episodeNumber=1,stepNumber=1):
        #Get the specific step
        step=self.steps.filter(episode__episodeNumber=episodeNumber,stepNumber=stepNumber)[0]
        #Get blue state
        blueState=json.loads(step.blueState)
        blueStateHostsInfo=[]
        #Add attributes to each blue state object
        #Note that "activity" and "compromised" are hardcoded (if change blue state processing have to change these)
        #Since each host has 2 extra attributes (activity and compromised), do hostIndex*2+x to get correct index
        print("BLUE STATE MAPPING: ", self.blueStateMapping)
        print("bluestateHosts: ", self.blueStateHosts)
        print("BLUE STATE: ", blueState)
        for hostIndex in range(0,len(self.blueStateHosts)):
            self.blueStateHosts[hostIndex].activity=self.blueStateMapping[0][blueState[hostIndex*2]]
            self.blueStateHosts[hostIndex].compromised=self.blueStateMapping[1][blueState[hostIndex*2+1]]
        #Get true state and add extra attributes to each true state host
        trueState=json.loads(step.trueState)
        print("TRUE STATE MAPPING: ", self.trueStateMapping)
        print("truestateHosts: ", self.trueStateHosts)
        print("TRUE STATE: ", trueState)
        for hostIndex in range(0,len(self.trueStateHosts)):
            self.trueStateHosts[hostIndex].known=self.trueStateMapping[0][trueState[hostIndex*3]]
            self.trueStateHosts[hostIndex].scanned=self.trueStateMapping[1][trueState[hostIndex*3+1]]
            self.trueStateHosts[hostIndex].accessed=self.trueStateMapping[2][trueState[hostIndex*3+2]]
        
        #Get blue state (as hosts per subnet)
        hostsPerSubnetBlue=[]
        for subnet in self.subnets:
            subnetHosts=[]
            for host in self.blueStateHosts:
                if host.subnet==subnet:subnetHosts.append(host)
            hostsPerSubnetBlue.append(subnetHosts)
        #Get true state (as hosts per subnet)
        hostsPerSubnetTrue=[]
        for subnet in self.subnets:
            subnetHosts=[]
            for host in self.trueStateHosts:
                if host.subnet==subnet:subnetHosts.append(host)
            hostsPerSubnetTrue.append(subnetHosts)
        #Set hosts/snet as instance attributes to be shared across the instance
        self.blueHostsPerSubnet,self.trueHostsPerSubnet=hostsPerSubnetBlue,hostsPerSubnetTrue
        #Set the reward, lastblueaction, lastredaction and reward
        self.lastBlueAction=self.blueActionMapping[step.blueActionTaken]
        self.lastRedAction=step.redActionTaken
        self.reward=step.reward
        #Get the next actions for red and blue
        #If there is a next step in episode, get the next step's actions
        if stepNumber<len(self.steps.filter(episode__episodeNumber=episodeNumber)):
            nextStep=self.steps.filter(episode__episodeNumber=episodeNumber,stepNumber=stepNumber+1)[0]
            self.nextBlueAction=self.blueActionMapping[nextStep.blueActionTaken]
            self.nextRedAction=nextStep.redActionTaken
        #If no next step, set next steps to end of episode
        else:
            self.nextBlueAction="End of Episode"
            self.nextRedAction="End of Episode"
#View to analyze previously played games
def analyzeGame(request):
    #Ensure that a game has been selected
    if request.POST:
        #Get hosts and subnets for the game. Using filter since there could be multiple subnets/hosts
        gameID=int(request.POST['gameId'])
        gameName=Game.objects.get(id=gameID).name
        subnets=Subnet.objects.filter(game__id=gameID).order_by('id')
        hosts=Host.objects.filter(subnet__game__id=gameID).order_by('id')
        mappings=Mapping.objects.filter(game__id=gameID)
        blueActionMapping=json.loads(mappings[0].blueActionMapping)
        blueStateMapping=json.loads(mappings[0].blueStateMapping)
        trueStateMapping=json.loads(mappings[0].trueStateMapping)
        episodes=Episode.objects.filter(game__id=gameID).order_by('episodeNumber')
        steps=Step.objects.filter(episode__game__id=gameID).order_by('episode__episodeNumber','stepNumber')
        stateTracker=StateTracker(hosts,subnets,blueActionMapping,blueStateMapping,trueStateMapping,episodes,steps,gameID, gameName)
        if "blueActionEpNumber" in request.POST:
            stateTracker.actionReturnNumber=int(request.POST['blueActionEpNumber'])
        #Save the stateTracker in session memory. Encoding as base64 to make JSON serializable (error otherwise)
        #Ref CHATGPT for encoding/decoding JSON compatible objects with pickle
        request.session['stateTracker']=base64.b64encode(pickle.dumps(stateTracker)).decode('utf-8')
        return render(request,'cyborgviewapp/analyzeGame.html', {"gameName":gameName,"gameId":gameID, "stateTrackerObj":stateTracker})
    else:
        return render(request,'cyborgviewapp/mainPage.html', {"message":"Please select a game to analyze"})


#View to view the game state steb by step
def stepView(request):
    #Prompt user if nothing passed in
    if not request.POST:
        return render(request,'cyborgviewapp/mainPage.html', {"message":"Please select a game to view"})
    else:
        #Get the state tracker from memory (it is base64 encoded for JSON compatibility - ref ChatGPT). Passing state tracker object from one view to other
        encodedStateTracker=request.session['stateTracker']
        encodedStateTracker=base64.b64decode(encodedStateTracker.encode('utf-8'))
        stateTracker=pickle.loads(encodedStateTracker)
        #If an episode and step number is passed in, modify the states accordingly
        if "selectEpisodeNumber" in request.POST and "selectStepNumber" in request.POST:
            episodeNumber=int(request.POST['selectEpisodeNumber'])
            stepNumber=int(request.POST['selectStepNumber'])  
            stateTracker.modifyStates(episodeNumber=episodeNumber,stepNumber=stepNumber)
            hosts=stateTracker.hosts
            subnets=stateTracker.subnets
            #Need length of steps and episodes for upper limit of sliders
            maxSteps=len(stateTracker.steps.filter(episode__episodeNumber=episodeNumber,episode__game__id=stateTracker.gameID))
            return render(request,'cyborgviewapp/stepView.html', {"hosts":hosts,"subnets":subnets,"stateTrackerObj":stateTracker,
                                                            "currentEpisode":episodeNumber,"currentStep":stepNumber
                                                        ,"maxSteps":maxSteps, "maxEpisodes":len(stateTracker.episodes)})
        #If episode and step not passed in, set both to 1!
        else:
            return render(request,'cyborgviewapp/stepView.html', {"stateTrackerObj":stateTracker,
                                                            "currentEpisode":1,"currentStep":1
                                                        ,"maxSteps":len(stateTracker.steps.filter(episode__episodeNumber=1)),
                                                        "maxEpisodes":len(stateTracker.episodes)})
#View to view past games (and delete them)
def viewPastGames(request):
    message=""
    #If game to be deleted, delete the game (per ID). Will delete all associated objects (episodes, steps, hosts, subnets)
    if "deleteGame" in request.POST:
        gameID=request.POST['gameId']
        game=Game.objects.get(id=gameID)
        game.delete()
        message="*Game has been deleted successfully"

    #Display all games. - to sort by descending order (so newest games are at the top)
    allGames = Game.objects.all().order_by('-date')
    return render(request,'cyborgviewapp/viewPastGames.html', {"pastGames":allGames, "message":message})

def aboutUs(request):
    return render(request,'cyborgviewapp/aboutUs.html', {})
def references(request):
    return render(request,'cyborgviewapp/references.html', {})
