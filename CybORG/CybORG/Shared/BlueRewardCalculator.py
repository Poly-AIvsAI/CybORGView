from collections import namedtuple

from CybORG.Shared import Scenario
from CybORG.Shared.RedRewardCalculator import DistruptRewardCalculator, PwnRewardCalculator
from CybORG.Shared.RewardCalculator import RewardCalculator


HostReward = namedtuple('HostReward','confidentiality availability')

class ConfidentialityRewardCalculator(RewardCalculator):
    # Calculate punishment for defending agent based on compromise of hosts/data
    def __init__(self, agent_name: str, scenario: Scenario):
        self.scenario = scenario
        self.adversary = scenario.get_agent_info(agent_name).adversary
        super(ConfidentialityRewardCalculator, self).__init__(agent_name)
        self.infiltrate_rc = PwnRewardCalculator(self.adversary, scenario)
        self.compromised_hosts = {}

    def reset(self):
        self.infiltrate_rc.reset()

    def calculate_reward(self, current_state: dict, action: dict, agent_observations: dict, done: bool) -> float:
        self.compromised_hosts = {}
        reward = -self.infiltrate_rc.calculate_reward(current_state, action, agent_observations, done)
        self._calculate_compromised_hosts()
        return reward

    def _calculate_compromised_hosts(self):
        for host, value in self.infiltrate_rc.compromised_hosts.items():
            self.compromised_hosts[host] = -1 * value

class AvailabilityRewardCalculator(RewardCalculator):
    # Calculate punishment for defending agent based on reduction in availability
    def __init__(self, agent_name: str, scenario: Scenario):
        super(AvailabilityRewardCalculator, self).__init__(agent_name)
        self.adversary = scenario.get_agent_info(agent_name).adversary
        self.disrupt_rc = DistruptRewardCalculator(self.adversary, scenario)
        self.impacted_hosts = {}

    def reset(self):
        self.disrupt_rc.reset()

    def calculate_reward(self, current_state: dict, action: dict, agent_observations: dict, done: bool) -> float:
        self.impacted_hosts = {}
        reward = -self.disrupt_rc.calculate_reward(current_state, action, agent_observations, done)
        self._calculate_impacted_hosts()
        return reward

    def _calculate_impacted_hosts(self):
        for host, value in self.disrupt_rc.impacted_hosts.items():
            self.impacted_hosts[host] = -1 * value

class HybridAvailabilityConfidentialityRewardCalculator(RewardCalculator):
    # Hybrid of availability and confidentiality reward calculator
    def __init__(self, agent_name: str, scenario: Scenario):
        super(HybridAvailabilityConfidentialityRewardCalculator, self).__init__(agent_name)
        self.availability_calculator = AvailabilityRewardCalculator(agent_name, scenario)
        self.confidentiality_calculator = ConfidentialityRewardCalculator(agent_name, scenario)
        
        #-----ADDED DICTIONARIES for MAPPING AVAILABILITYValue to NUMBERS FOR BLOCK AND ISOLATE
        self.blockMapping={
            "None": 0.1,
            "Low":0.1,
            "Medium":0.2,
            "High":0.3
        }
        self.isolateMapping={
            "None": 0.1,
            "Low":0.2,
            "Medium":0.4,
            "High":0.5
        }
        #------END OF ADDED--------
    def reset(self):
        self.availability_calculator.reset()
        self.confidentiality_calculator.reset()

    #------ADDED TO INCLUDE BLOCK AND ISOLATE INTO THE SCORING--------
    #currentState is TRUE observation
    def addBlockAndIsolateToScore(self,reward,currentState):
        #In scenario, there is ConfidentialityValue and AvailabilityValue

        for host in currentState.keys():
            if host == 'success':
                continue
            #If hosts are blocked, reduce reward for each blocked host
            if currentState[host]["Blocked"]:
                #Value based on blocked host, not source (Operation->Operation same as User->Operation for example)
                for host in currentState[host]["Blocked"]:
                    #AvailabilityValue in host, scenario attribute in confientiality calculator so call from that object (alt could just set scenario as attribute for this class)
                    reward -= self.blockMapping["Medium"] if "AvailabilityValue" not in self.confidentiality_calculator.scenario.get_host(host) else self.blockMapping[self.confidentiality_calculator.scenario.get_host(host).get("AvailabilityValue")]
            #If hosts are isolated, reduce reward for each isolated host based on availability value
            if currentState[host]["Isolated"]:
                #AvailabilityValue in host, scenario attribute in confientiality calculator so call from that object (alt could just set scenario as attribute for this class)
                reward -= self.isolateMapping["Medium"] if "AvailabilityValue" not in self.confidentiality_calculator.scenario.get_host(host) else self.isolateMapping[self.confidentiality_calculator.scenario.get_host(host).get("AvailabilityValue")]
                if host=="User0":reward-=3 #Make reward VERY negative if just isolating initial foothold (to stop from exploiting this)
        return reward
    #-------END OF ADDED--------

    def calculate_reward(self, current_state: dict, action: dict, agent_observations: dict, done: bool) -> float:
        reward = self.availability_calculator.calculate_reward(current_state, action, agent_observations, done) \
                 + self.confidentiality_calculator.calculate_reward(current_state, action, agent_observations, done)
        self._compute_host_scores(current_state.keys())
        #---ADDED to include block and isolate into the scoring
        reward=self.addBlockAndIsolateToScore(reward,current_state)
        #---END OF ADDED
        return reward

    def _compute_host_scores(self, hostnames):
        self.host_scores = {}
        compromised_hosts = self.confidentiality_calculator.compromised_hosts
        impacted_hosts = self.availability_calculator.impacted_hosts
        for host in hostnames:
            if host == 'success':
                continue
            compromised = compromised_hosts[host] if host in compromised_hosts else 0
            impacted = impacted_hosts[host] if host in impacted_hosts else 0
            reward_state = HostReward(compromised,impacted)  
                                    # confidentiality, availability
            self.host_scores[host] = reward_state
