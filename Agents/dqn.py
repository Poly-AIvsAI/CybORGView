#Ref: https://github.com/keon/deep-q-learning/blob/master/dqn_batch.py and https://github.com/abhisheksuran/Reinforcement_Learning/blob/master/Atari_DQN_image.ipynb
import numpy as np
import random
from collections import deque
from keras.models import Sequential, load_model
from keras.layers import Dense, Flatten
from keras.optimizers import Adam
from collections import deque
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions.categorical import Categorical
import random
from CybORG import CybORG
import inspect
from CybORG.Agents import B_lineAgent13, GreenAgent, BlueMonitorAgent, RedMeanderAgent, OrigB_lineAgent
from CybORG.Agents.Wrappers import ChallengeWrapper, OpenAIGymWrapper, EnumActionWrapper, FixedFlatWrapper
from pprint import pprint
from CybORG.Agents.Wrappers.TrueTableWrapper import true_obs_to_table
from CybORG.Shared.Actions.AbstractActions.Impact import Impact
import matplotlib.pyplot as plt
import time
from Agents.customWrapper import CustomBlueWrapper
from pathlib import Path
import datetime
import json


class QNetwork(nn.Module):
    def __init__(self, actionDim: int, stateDim: int, learnRate, hiddenDimVector: list[int]=[256,128,64]):
        super().__init__()
        self.actor = torch.nn.Sequential(
            torch.nn.Linear(stateDim, hiddenDimVector[0]),
            torch.nn.ReLU(),
            torch.nn.Linear(hiddenDimVector[0], hiddenDimVector[1]),
            torch.nn.ReLU(),
            torch.nn.Linear(hiddenDimVector[1], hiddenDimVector[2]),
            torch.nn.ReLU(),
            torch.nn.Linear(hiddenDimVector[2], actionDim),
        )
        self.optimizer = optim.Adam(self.parameters(), lr=learnRate)
        self.criterion=nn.MSELoss() #Loss function that chatGPT recommended XD
        self.device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
        self.to(self.device)

    def forward(self, state):
        dist = self.actor(state)
        return dist

#Define the DQN Agent
class DQNAgent:
    def __init__(self, stateSize, actionSize, epsilon=0.99, queueSize=300, gamma=0.95,epsilonDecay=0.995,learningRate=0.001):
        self.stateSize=stateSize #Number of states
        self.actionSize=actionSize #Number of actions
        self.memory=deque(maxlen=queueSize) #Once this max length is reached, will remove oldest experiences
        self.gamma=gamma #Discount factor
        self.epsilon=epsilon #Exploration rate (decays over time)
        self.epsilonMin=0.001 #Minimum value of epsilon (0.1% chance of exploration)
        self.epsilonDecay=epsilonDecay #Rate to decay epsilon
        self.learningRate=learningRate #Learning rate to control step size during gradient descent
        self.model=self.getQNetwork(actionSize,stateSize, self.learningRate)
        self.targetModel=self.getQNetwork(actionSize, stateSize, self.learningRate)

    #Define the model used to represent the Q-Table (Q-Function)
    def getQNetwork(self, numActions, stateSize, learnRate):
        model=QNetwork(numActions, stateSize, learnRate)
        return model
    
    #Store the state, action, reward, next state and done in the memory
    def remember(self, state, action, reward, nextState, done):
        self.memory.append((state, action, reward, nextState, done))
    
    #Choose an action based on the epsilon-greedy policy
    def get_action(self, state, actionSpace=None):
        #If explore (epsiolon chance of choosing randomly)
        if np.random.rand() <= self.epsilon:
            return random.randrange(self.actionSize)
        
        #If not exploring, pick action with highest Q-value
        obs = torch.tensor([state], dtype=torch.float).to(self.model.device)
        actValues = self.model(obs)
        return torch.argmax(actValues[0]).item()
    
    #Set target model's weights to equal the model's weights
    def updateTargetModel(self):
        #State dict returns dictionary containing all parameters (weights and biases)
        #Then just load that state dict into target model
        self.targetModel.load_state_dict(self.model.state_dict())

    #Train the model using the memory (queue of samples gathered over episodes)
    def train(self, batchSize):
        #Train models in batches for efficiency and to avoid overfitting/noise
        if len(self.memory) < batchSize:
            return
        #Take sample of random minibatch of experiences
        minibatch = random.sample(self.memory, batchSize)

        states, targetsF=[], [] #Empty lists to hold states and target Q-values for batch training
        
        for state, action, reward, nextState, done in minibatch:
            #State and next state (next state for computing loss against prediction)
            stateTensor=torch.tensor(state, dtype=torch.float32).to(self.model.device).unsqueeze(0)
            nextStateTensor=torch.tensor(nextState,dtype=torch.float32).to(self.model.device).unsqueeze(0)
            
            with torch.no_grad(): #Disable tracking gradient
                targetF = self.model(stateTensor).clone() #Calculate target Q-value
                #If episode not done, add discounted max Q-value of Q-value of next state (predicted by target model)
                if not done:
                    #Use target to get the Q-values for the next state
                    nextQValues=self.targetModel(nextStateTensor)
                    #Really just doing TD here (one step ahead of current Q-value)
                    targetF[0,action] = reward + self.gamma * nextQValues.max().item()
                else:
                    #If final episode, no next state so just set target Q-value to step's reward
                    targetF[0,action] = reward
                
            #Store state and updated Q-values for batch training.
            states.append(state)
            targetsF.append(targetF.squeeze(0).tolist())
        
        statesTensor=torch.tensor(states,dtype=torch.float32).to(self.model.device)
        targetsFTensor=torch.tensor(targetsF,dtype=torch.float32).to(self.model.device)

        self.model.optimizer.zero_grad()
        predictions=self.model(statesTensor)
        loss=self.model.criterion(predictions,targetsFTensor)
        loss.backward()
        self.model.optimizer.step()

    #Decay epsilon to reduce exploration (prioritize exploitation)
    def decayEpsilon(self):
        if self.epsilon > self.epsilonMin:
            self.epsilon *= self.epsilonDecay

def saveGraph(totalTrgTime,epRewards, numEps, numSteps, title='PERFORMANCE OVER EPISODES FOR DQN'):
    plt.plot(epRewards)
    plt.xlabel('Episode')
    plt.ylabel('Total Reward')
    plt.title(title)
    description=f"""*Training took {totalTrgTime} seconds for {numEps} episodes and {numSteps} steps per episode.
    """
    plt.subplots_adjust(bottom=0.3)
    plt.text(-0.1, -0.3, description, transform=plt.gca().transAxes, fontsize=8, verticalalignment='center')
    plt.savefig(f'/home/users/tholl/CageChallenge2LLM/ModifiedCybORG/figures/TuningGraph{int(time.time())}.png')
    plt.clf() #Clear figure


class PlayGame:
    def __init__(self,numEps=150,numSteps=32,batchSize=8,queueSize=300,
                gamma=0.9,epsilon=0.95,epsilonDecay=0.995,learningRate=0.001, saveToDB=False):
        self.numEps=numEps
        self.numSteps=numSteps
        self.queueSize=queueSize
        self.gamma=gamma
        self.epsilon=epsilon
        self.epsilonDecay=epsilonDecay
        self.learningRate=learningRate
        self.saveToDB=saveToDB
        self.batchSize=batchSize
        path=Path(__file__).parent.parent
        path:str = path/'CybORG/CybORG/Shared/Scenarios/scenario_13hosts_3subnets.yaml'
        agents:dict={
            'Red': B_lineAgent13,
            'Green': GreenAgent
        }
        #If don't specify agents in environment, they default to sleep agents
        cyborg:CybORG = CybORG(path,'sim',agents=agents)
        #env:ChallengeWrapper = ChallengeWrapper(env=cyborg, agent_name='Blue')
        self.env:CustomBlueWrapper=CustomBlueWrapper(env=cyborg)
       

    def playRound(self):
        stateSize=self.env.observation_space.shape[0]
        actionSize=self.env.action_space.n
        agent=DQNAgent(stateSize,actionSize,epsilon=self.epsilon,queueSize=self.queueSize,gamma=self.gamma,
                    epsilonDecay=self.epsilonDecay,learningRate=self.learningRate)
        targetUpdateSteps=150 #Number of steps to update target NN to main NN
        totalRewards=0
        epRewardHistory=[]
        startTime=time.time()
        episodeStepData=[]   
        for ep in range(self.numEps):
            epReward=0
            obs=self.env.reset()
            if self.saveToDB:
                #Episode step data format: [redActions, blueActions, rewards, redStates, blueStates, stepNumber]
                episodeStepData.append([[],[],[],[],[],[]])
            for step in range(self.numSteps):
                action=agent.get_action(obs)
                nextObs, reward, done, info = self.env.step(action, step)
                totalRewards+=reward
                #Reshaping obs not required for pytorch
                #nextObs = np.reshape(nextObs,[1,stateSize])
                agent.remember(obs, action, reward, nextObs, done)
                obs=nextObs

                if step % self.batchSize == 0 and step >=1:
                    agent.train(self.batchSize)
                    agent.decayEpsilon()
                    totalRewards=0
                if step % targetUpdateSteps == 0:
                    agent.updateTargetModel()
                epReward+=reward
                if self.saveToDB:
                    #Just doing raw red action to stop overhead of preprocessing every step
                    episodeStepData[ep][0].append(str(self.env.get_last_action('Red')))
                    #self.episodeData[ep][0].append(self.possibleRedActions.index(str(self.env.get_last_action('Red'))))
                    #Vectorized Blue action taken
                    episodeStepData[ep][1].append(action)
                    #Float Step reward
                    episodeStepData[ep][2].append(reward)
                    #Vectorized True State
                    episodeStepData[ep][3].append(json.dumps(self.env.getTrueState(vectorized=True)))
                    #Vectorized Blue State (casting to list since nd array not serializable)
                    episodeStepData[ep][4].append(json.dumps(obs.tolist()))
                    #Step number
                    episodeStepData[ep][5].append(step+1)
            print(f"Episode {ep} took {time.time()-startTime} seconds and got reward: {epReward} and total steps: {step+1}")
            epRewardHistory.append(epReward)
        if self.saveToDB:
            return episodeStepData,epRewardHistory
        return epRewardHistory

if __name__=='__main__':
    startTime=time.time()
    rewards=[]
    for i in range(0,10):
        newGame=PlayGame(numEps=500)
        rewardForEps=newGame.playGame(numEps=500,hyperParameterTuning=True)
        rewards.append(rewardForEps[0])
    averageRewards=np.mean(np.array(rewards),axis=0)
    saveGraph(time.time()-startTime,averageRewards, 50, 32)
