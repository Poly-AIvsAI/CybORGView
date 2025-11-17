#From https://github.com/philtabor/Youtube-Code-Repository/blob/master/ReinforcementLearning/PolicyGradient/PPO/torch/main.py
import os
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions.categorical import Categorical
import gym
import matplotlib.pyplot as plt
import numpy as np
from CybORG import CybORG
import inspect
from CybORG.Agents import B_lineAgent13,GreenAgent
from CybORG.Agents.Wrappers import ChallengeWrapper, OpenAIGymWrapper, EnumActionWrapper, FixedFlatWrapper
from pprint import pprint
from CybORG.Agents.Wrappers.TrueTableWrapper import true_obs_to_table
from CybORG.Shared.Actions.AbstractActions.Impact import Impact
import matplotlib.pyplot as plt
import time
import datetime
from CybORG.Shared.Actions.AbstractActions.Impact import Impact #For checking if action is Impact (for terminating condition)
from CybORG.Shared.Actions import BlockTraffic, AllowTraffic, IsolateHost, UnIsolateHost
from pathlib import Path
import json
import sys
import os
import sqlite3
import math
# import #wandb
#In case calling from different location, need to add to path (or can add to PYTHONPATH or install as python module)
from Agents.customWrapper import CustomBlueWrapper

#wandbLogDict={}
groupName="PPOArchivedBaselineNegative"
class ActorNetwork(nn.Module):
    def __init__(self, actionDim: int, stateDim: int, learnRate, hiddenDimVector: list[int]=[128,128,128]):
        super().__init__()
        self.actor = torch.nn.Sequential(
            torch.nn.Linear(stateDim, hiddenDimVector[0]),
            torch.nn.ReLU(),
            torch.nn.Linear(hiddenDimVector[0], hiddenDimVector[1]),
            torch.nn.ReLU(),
            torch.nn.Linear(hiddenDimVector[1], hiddenDimVector[2]),
            torch.nn.ReLU(),
            torch.nn.Linear(hiddenDimVector[2], actionDim),
            nn.Softmax(dim=-1)
        )
        self.optimizer = optim.Adam(self.parameters(), lr=learnRate)
        self.device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
        self.to(self.device)

    def forward(self, state):
        dist = self.actor(state)
        #Using Categorical to allow easy sampling and log_prob calculation (and because recommended by Phil)
        dist = Categorical(dist)
        return dist

    def save_checkpoint(self):
        torch.save(self.state_dict(), self.checkpoint_file)

    def load_checkpoint(self, checkpoint):
        self.load_state_dict(torch.load(checkpoint))
        #self.load_state_dict(torch.load(self.checkpoint_file))

class CriticNetwork(nn.Module):
    def __init__(self, stateDim: int, learnRate, hiddenDimVector: list[int]=[128,128,128]):
        super().__init__()
        self.critic = torch.nn.Sequential(
            torch.nn.Linear(stateDim, hiddenDimVector[0]),
            torch.nn.ReLU(),
            torch.nn.Linear(hiddenDimVector[0], hiddenDimVector[1]),
            torch.nn.ReLU(),
            torch.nn.Linear(hiddenDimVector[1], hiddenDimVector[2]),
            torch.nn.ReLU(),
            torch.nn.Linear(hiddenDimVector[2], 1)
        )

        self.optimizer = optim.Adam(self.parameters(), lr=learnRate)
        self.device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
        self.to(self.device)

    def forward(self, state):
        value = self.critic(state)
        return value

    def save_checkpoint(self):
        torch.save(self.state_dict(), self.checkpoint_file)

    def load_checkpoint(self, checkpoint):
        self.load_state_dict(torch.load(checkpoint))
        #self.load_state_dict(torch.load(self.checkpoint_file))

class Agent:
    def __init__(self, actionSize, stateSize, gamma=0.99, policyLR=0.0003, criticLR=0.0003, gaeLambda=0.95,
            policyClip=0.1, epochs=10):
        self.gamma = gamma
        self.policyClip = policyClip
        self.epochs = epochs
        self.gaeLambda = gaeLambda

        self.actor = ActorNetwork(actionSize, stateSize, policyLR)
        self.critic = CriticNetwork(stateSize, criticLR)

    #Explained Variance quanitfies how well critic explains returns
    def calcExplainedVariance(self, yTrue, yPred):
        varY = np.var(yTrue)
        return 1 - np.var(yTrue - yPred) / (varY + 1e-8)
    #Save the model. Save using state_dict is the recommended approach per https://pytorch.org/tutorials/beginner/saving_loading_models.html
    def savePolicyModel(self, path):
        torch.save(self.actor.state_dict(), path)
    
    #Load the model. Since using state_dict, need to instantiate the model first and then load the learned parameters
    def loadPolicyModel(self, path):
        self.actor.load_state_dict(torch.load(path))

    def saveCriticModel(self,path):
        torch.save(self.critic.state_dict(), path)
    
    def loadCriticModel(self,path):
        self.critic.load_state_dict(torch.load(path))
        
    def getAction(self, observation):
        state = torch.tensor([observation], dtype=torch.float).to(self.actor.device)
        dist = self.actor(state)
        value = self.critic(state)
        return dist,value
        # COMMENTING THIS OUT TO APPLY ACTION MASKING!
        # action = dist.sample()
        # probs = torch.squeeze(dist.log_prob(action)).item()
        # action = torch.squeeze(action).item()
        # value = torch.squeeze(value).item()
        # return action, probs, value

    def computeAdvantage(self,rewardArr, donesArr, criticVals):

        #GAE ripped off from stablebaseline3 (https://stable-baselines3.readthedocs.io/en/master/modules/ppo.html)
        advantage = np.zeros(len(rewardArr), dtype=np.float32)
        last_gae_lam = 0  # Tracks accumulated advantage
        
        #Go in reverse to do it in single pass
        for t in reversed(range(len(rewardArr) - 1)): 
            next_non_terminal = 1 - int(donesArr[t])  # Next value to 0 if done=True, 1 otherwise

            #TD(1) getting difference between actual reward & next criticVal*discount and critic's estimate (criticVals[t])
            delta = rewardArr[t] + self.gamma * criticVals[t + 1] * next_non_terminal - criticVals[t]

            #Add discounted past (future, but past since going backwards) to the discount
            last_gae_lam = delta + self.gamma * self.gaeLambda * next_non_terminal * last_gae_lam
            
            advantage[t] = last_gae_lam  # Store computed advantage

        return torch.tensor(advantage).to(self.actor.device)
    
    # #Calculating advantage vector using Phil's alg (ref: https://github.com/philtabor/Youtube-Code-Repository/blob/master/ReinforcementLearning/PolicyGradient/PPO/torch/ppo_torch.py)
    # def computeAdvantage(self,rewardArr, donesArr, criticVals):
    #     advantage = np.zeros(len(rewardArr), dtype=np.float32)
    #     #Go through each step that was taken in the array
    #     for t in range(len(rewardArr)-1):
    #         discount = 1
    #         a_t = 0
    #         #Go through each step to the end of the episode
    #         for k in range(t, len(rewardArr)-1):
    #             #Calculate the advantage of the step
    #             #Advantage for every step calculated by using one-step TD learning (critic's value prediction vs * actual  reward + next state's value)
    #             a_t += discount*(rewardArr[k] + self.gamma*criticVals[k+1]*\
    #                     (1-int(donesArr[k])) - criticVals[k])
    #             #Exponentially decrease discount to give more weight to closer steps
    #             discount *= self.gamma*self.gaeLambda
    #         advantage[t] = a_t
    #     return torch.tensor(advantage).to(self.actor.device)

    def learn(self, trainingData, env, device, maskDist=False):
        criticLossArr=[]
        actorLossArr=[]
        criticValsArr=[]
        returnsArr=[]
        criticPredsArr=[]
        entropyArr=[]
        for epoch in range(self.epochs):
            #Unpack the training data
            obsArr, actionArr, oldProbArr, criticVals,\
            rewardArr, donesArr, batches = trainingData
            #Compute the advantage for how favorable each action is
            advantage=self.computeAdvantage(rewardArr, donesArr, criticVals)
            criticVals = torch.tensor(criticVals).to(self.critic.device)
            #Iterate through each batch            
            for batch in batches:
                states = torch.tensor(obsArr[batch], dtype=torch.float).to(self.actor.device)
                oldProbs = torch.tensor(oldProbArr[batch]).to(self.actor.device)
                actions = torch.tensor(actionArr[batch]).to(self.actor.device)
                #Get the current distribution and critic value of the state
                dist=self.actor(states)

                #These are new criticVal sampled from new critic policy
                criticVal = self.critic(states)
                criticVal = torch.squeeze(criticVal)

                #Computing the ratio between the old policy and new policy to determine how much to update
                newProbs = dist.log_prob(actions)
                probRatio = newProbs.exp() / oldProbs.exp()
                #prob_ratio = (new_probs - old_probs).exp()
                #Multiplying probability ratio by advantage (to get critic's input)
                weightedProbs = advantage[batch] * probRatio
                #Clamping the ratio to prevent too large of an update
                weightedClippedProbs = torch.clamp(probRatio, 1-self.policyClip,
                        1+self.policyClip)*advantage[batch]
                #Taking negative of actor loss since want to maximize reward
                actorLoss = -torch.min(weightedProbs, weightedClippedProbs).mean()

                #Computing the "real" value of state (to calculate loss for back prop)
                returns = advantage[batch] + criticVals[batch]
                criticLoss = (returns-criticVal).pow(2)
                criticLoss = criticLoss.mean()
                #Calculated the entropy in the new distribution (stable baseline implementation)
                entropy = dist.entropy()
                totalLoss = actorLoss + 0.5*criticLoss
                #Pytorch by default accumulates gradients, so clear to ensure no interference
                self.actor.optimizer.zero_grad()
                self.critic.optimizer.zero_grad()
                #Since total_loss was calculated using actor and critic, will automatically calculate gradients for both
                totalLoss.backward()
                #Move in single step of LR towards opposite direction of gradient (to minimize loss)
                self.actor.optimizer.step()
                self.critic.optimizer.step()
                criticLossArr.append(criticLoss)
                actorLossArr.append(actorLoss)
                criticValsArr.append(criticVal.mean().item())
                entropyArr.append(entropy.mean().item())
                #For calculating explained variance (how good the critic is at predicting)
                returnsArr.append(criticVal.detach().cpu().numpy())
                criticPredsArr.append(returns.detach().cpu().numpy())
        flatReturns=np.concatenate(returnsArr)
        flatCritic=np.concatenate(criticPredsArr)
        explainedVariance = self.calcExplainedVariance(flatCritic,flatReturns)
        #wandbLogDict[f"{groupName}ExplainedVariance"] = explainedVariance


        #wandbLogDict[f"{groupName}AvgEntropy"] = sum(entropyArr) / len(entropyArr)
        #wandbLogDict[f"{groupName}AvgCriticVal"] = sum(criticValsArr) / len(criticValsArr)
        #wandbLogDict[f"{groupName}AvgCritLoss"] = sum(criticLossArr) / len(criticLossArr)
        #wandbLogDict[f"{groupName}AvgActLoss"] = sum(actorLossArr) / len(actorLossArr)
        #wandbLogDict[f"{groupName}AvgAdv"] = sum(advantage) / len(advantage)
def genBatchIndexes(batchSize:int, dataSize:int):
    batch_start = np.arange(0, dataSize, batchSize)
    indices = np.arange(dataSize, dtype=np.int64)
    np.random.shuffle(indices)
    batches = [indices[i:i+batchSize] for i in batch_start]
    return batches

#Class for tracking the progress of a game (for making charts and stuff)
class gameTracker:
    def __init__(self):
        self.totalActions=[]
        self.actionsPerEpisode=[]
        self.rewardPerAction=[]
        self.episodeRewardHistory=[]

#llmHelp = if LLM is helping with decision. If yes then type is None, Featurespace, Masking
class PlayGame:
    def __init__(self,numEps:int=100,numSteps:int=32,batchSize:int=8,trgInterval=32,
               policyLR=1e-3,valueLR=1e-3,epochs=10,policyClip=0.2,saveModelPath=False,
               saveToDB=False):
        self.numEps=numEps
        self.numSteps=numSteps
        self.batchSize=batchSize
        self.trgInterval=trgInterval
        self.policyLR=policyLR
        self.valueLR=valueLR
        self.epochs=epochs
        self.policyClip=policyClip
        self.saveModelPath=saveModelPath

        path=Path(__file__).parent.parent
        path:str = path/'CybORG/CybORG/Shared/Scenarios/scenario_13hosts_3subnets.yaml'
        agents:dict={
            'Red': B_lineAgent13,
            'Green': GreenAgent
        }
        self.hostToActOn=None
        #If don't specify agents in environment, they default to sleep agents
        self.cyborg:CybORG = CybORG(path,'sim',agents=agents)
        #env:ChallengeWrapper = ChallengeWrapper(env=cyborg, agent_name='Blue')
        self.env:CustomBlueWrapper=CustomBlueWrapper(env=self.cyborg)
        #If save to database is set then save to database!
        self.saveToDB=saveToDB
        if self.saveToDB:
            #Episode step data format: [redActions, blueActions, rewards, redStates, blueStates, stepNumber]
            self.episodeStepData=[]
            self.possibleRedActions=self.env.getActionMapping('Red')
        self.device=torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    
    def saveGraph(self,totalTrgTime,epRewards, numEps, numSteps, title="PERFORMANCE OVER EPISODES"):
        plt.plot(epRewards)
        plt.xlabel('Episode')
        plt.ylabel('Total Reward')
        plt.title(title)
        description=f"""*Training took {totalTrgTime} seconds for {numEps} episodes and {numSteps} steps per episode.
        """
        plt.subplots_adjust(bottom=0.3)
        plt.text(-0.1, -0.3, description, transform=plt.gca().transAxes, fontsize=8, verticalalignment='center')
        #plt.savefig(f'/home/users/tholl/CageChallenge2LLM/ModifiedCybORG/figures/TuningGraph{int(time.time())}.png')
        plt.savefig(f'/home/users/tholl/CageChallenge2LLM/ModifiedCybORG/figures/TuningGraph{int(time.time())}.png')
        plt.clf() #Clear figure

    def playRound(self):
        lastEpReward=-10000 #Last episode reward
        lastActions=[] #just for debugging
        startTime=time.time() #Calculate how long training takes

        actionSize=len(self.env.possibleActions) #Changing since self.env converts actionSpace into int (if want to do multiple runs)
        stateSize=self.env.observation_space.shape[0]
        ppoAgent = Agent(actionSize=actionSize,stateSize=stateSize,policyLR=self.policyLR,criticLR=self.valueLR,
                        policyClip=self.policyClip,epochs=self.epochs)
        #Total steps exists outside loop since training can happen over multiple episodes
        totalSteps=0
        epRewardHistory=[]
        for ep in range(0,self.numEps):
            if self.saveToDB:
                #Episode step data format: [redActions, blueActions, rewards, redStates, blueStates, stepNumber]
                self.episodeStepData.append([[],[],[],[],[],[]])
            #Training data format: [state, action, oldProb, criticValue, reward, done]
            trainingData:list=[[],[],[],[],[],[]]
            obs=self.env.reset()

            epReward=0
            # obs=self.addActionToObs(obs) #For Dr. Ranwa's suggestion of using RL agent for feature space modification
            for step in range(0, self.numSteps):
                totalSteps+=1 #Calling at top so doesn't learn on first step
                dist,criticVal=ppoAgent.getAction(obs)
                action = dist.sample()
                prob = torch.squeeze(dist.log_prob(action)).item()
                action = torch.squeeze(action).item()
                criticVal = torch.squeeze(criticVal).item()

        
                nextObs,reward,done,_=self.env.step(action,timeStep=step)
                # reward = (((reward + 13.1) / (13.1)) * 5) - 2.5
                #Add the Pretrained RL agent's recommendation to the observation space! (Dr. Ranwa's recommendation of using RL agent for feature space modification instead of LLM)
                # nextObs=self.addActionToObs(nextObs)
 
                #Add the output of the step to the training data
                bundledData=enumerate([obs,action,prob,criticVal,reward,done])
                for i, data in bundledData:
                    trainingData[i].append(data)

                #Learn from the training data
                if totalSteps % self.trgInterval == 0:
                    #Convert training data to np arrays (to support advanced indexing for batching)
                    for j in range(0,len(trainingData)):
                        trainingData[j]=np.array(trainingData[j])
                    #Add the batch indexes to the training data (last element)
                    trainingData.append(genBatchIndexes(self.batchSize,len(trainingData[0])))
                    ppoAgent.learn(trainingData, self.env, self.device)
                    #Clear the data
                    trainingData=[[],[],[],[],[],[]]
                obs=nextObs
                epReward+=reward
                if self.saveToDB:
                    #Just doing raw red action to stop overhead of preprocessing every step
                    self.episodeStepData[ep][0].append(str(self.env.get_last_action('Red')))
                    #self.episodeData[ep][0].append(self.possibleRedActions.index(str(self.env.get_last_action('Red'))))
                    #Vectorized Blue action taken
                    self.episodeStepData[ep][1].append(action)
                    #Float Step reward
                    self.episodeStepData[ep][2].append(reward)
                    #Vectorized True State
                    self.episodeStepData[ep][3].append(json.dumps(self.env.getTrueState(vectorized=True)))
                    #Vectorized Blue State (casting to list since nd array not serializable)
                    self.episodeStepData[ep][4].append(json.dumps(obs.tolist()))
                    #Step number
                    self.episodeStepData[ep][5].append(step+1)
                if done: break
                #Just for debugging
                if ep > self.numEps-2: lastActions.append([str(self.env.env.environment_controller.get_last_action("Blue")),str(self.env.env.environment_controller.get_last_action("Red"))])
            
            epRewardHistory.append(epReward)
            #wandbLogDict[f"{groupName}EpReward"]=epReward
            print(f"Episode {ep} took {time.time()-startTime} seconds and got reward: {epReward} and total steps: {step+1}")
            #wandb.log(#wandbLogDict)
            #wandbLogDict.clear()
        if self.saveToDB:
            return self.episodeStepData,epRewardHistory
        if self.hyperParameterTuning:
            return epRewardHistory, time.time()-startTime
        
        return epRewardHistory

if __name__=="__main__":
    batchSize=16
    trgInterval=16
    criticLR=0.001
    policyLR=0.001
    policyClip=0.15
    newGame=PlayGame(numEps=500,batchSize=batchSize, trgInterval=trgInterval,
                    policyLR=policyLR, valueLR=criticLR, policyClip=policyClip)
    startTime=time.time()
    #Take average of 5 rounds and graph it!
    rewards=[]
    # newGame=PlayGame(numEps=100,llmHelp="actionMasking", llmPromptType="sentence")
    
    #Y is how many rounds to run, i is iterations per round
    for y in range(0,1):
        for i in range(0,10):
            rewards.append(newGame.playRound())
        averageRewards=np.mean(np.array(rewards),axis=0)
        newGame.saveGraph(time.time()-startTime,averageRewards, 100, 32)