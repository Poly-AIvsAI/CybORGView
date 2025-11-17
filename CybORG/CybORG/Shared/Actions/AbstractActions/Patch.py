from ipaddress import IPv4Address, IPv4Network
from CybORG.Shared.Actions import Action
from CybORG.Shared import Observation
from CybORG.Simulator.State import State

class Patch(Action):
    """Abstract parent class of all actions that control traffic."""
    def __init__(self, session, agent, hostname: str):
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
        self.hostname=hostname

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
        if state.patchedHosts[self.hostname] <=0.7:
            state.patchedHosts[self.hostname]+=0.3
        else:
            state.patchedHosts[self.hostname]=1
        return Observation(True)
    
    def __str__(self):
        return f"{self.__class__.__name__} {self.hostname}"