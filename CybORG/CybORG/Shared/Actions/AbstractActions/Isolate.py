from ipaddress import IPv4Address, IPv4Network
from CybORG.Shared.Actions import Action
from CybORG.Shared import Observation
from CybORG.Simulator.State import State

class IsolateParent(Action):
    """Abstract parent class of isolate actions."""
    def __init__(self, session, agent):
        """ 
        Parameters
        ----------
        session : int
            session id
        agent : str
            agent name
        """
        super().__init__()
        self.agent = agent
        self.session = session
        self.priority = 1
        self.isolateCost=0

    def sim_execute(self, state: State) -> Observation:
        """The function that is called when the action is performed/executed.
        
        Checks that the action to be performed is valid (agent and session details)
        
        Parameters
        ----------
        state: State
            current state of the environment
        
        Returns
        -------
        :Observation
        """
        session_is_active = False
        if self.agent in state.sessions and self.session in state.sessions[self.agent]:
            session_is_active = state.sessions[self.agent][self.session].active
        if not session_is_active:
            #print("No active session found.")
            return Observation(False)
        return self.execute_isolate_control(state)
    
    def execute_control_traffic(self, state: State):
        """Abstract function to be implemented by child class."""
        raise NotImplementedError
    
    @property
    def cost(self):
        #Reset to 0 every time to ensure not always penalizing
        costToReturn=self.isolateCost
        self.isolateCost=0
        return costToReturn

class IsolateHost(IsolateParent):
    def __init__(self, session: int, agent: str, hostname: str):
        super().__init__(session, agent)
        self.hostname=hostname

    def execute_isolate_control(self, state: State) -> Observation:
        if self.hostname in state.isolateList:
            #print(f"'{self.hostname}' is already in isolateList.")
            self.isolateCost=-1 #Add penalty if trying to isolate an already isolated host
            return Observation(False)

        #COMMENTED OUT THIS OUT
        #THIS IS TO RESUME SESSIONS ONCE HOST IS UNISOLATED TO SIMULATE PERSISTENCE
        #Go through existing red sessions and remove any that have the isolated host (as source or target)
        # sessionsToRemove=[]
        # for session in state.sessions['Red']:
        #     if state.sessions["Red"][session].host == self.hostname:
        #         #Make sure don't delete original session!
        #         if "Red" in state.hosts[self.hostname].original_sessions:
        #             if session not in state.hosts[self.hostname].original_sessions["Red"]:
        #                 sessionsToRemove.append(session)
        #                 continue
        #     childSessionsToRemove=[]
        #     for childSession in state.sessions['Red'][session].children:
        #         if state.sessions['Red'][session].children[childSession].host == self.hostname:
        #             childSessionsToRemove.append(childSession)
        #     if childSessionsToRemove:
        #         for childKey in childSessionsToRemove:
        #             del state.sessions['Red'][session].children[childKey]
        # if sessionsToRemove:
        #     for key in sessionsToRemove:
        #         del state.sessions['Red'][key]
        #         state.hosts[self.hostname].sessions["Red"].remove(key)
        state.isolateList.append(self.hostname)
        return Observation(True)
    def __str__(self):
        return f"{self.__class__.__name__} {self.hostname}"

class UnIsolateHost(IsolateParent):
    def __init__(self, session: int, agent: str, hostname: str):
        super().__init__(session, agent)
        self.hostname=hostname

    def execute_isolate_control(self, state: State) -> Observation:
        if self.hostname in state.isolateList:
            state.isolateList.remove(self.hostname)
            return Observation(True)
        #print(f"'{self.targetHostName}' is not blocked by '{self.hostname}'.")
        self.isolateCost=-1 #Add penalty if trying to isolate an already isolated host
        return Observation(False)
    def __str__(self):
        return f"{self.__class__.__name__} {self.hostname}"
