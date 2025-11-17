from ipaddress import IPv4Address

from CybORG.Shared import Observation
from CybORG.Shared.Actions import Action
from CybORG.Shared.Actions.ConcreteActions.Portscan import Portscan


class DiscoverNetworkServices(Action):
    """
    High Level Action that allows an agent to identify services on a host as a prerequisite for running an exploit.

    Calls the low level action PortScan then modifies the observation. Must be used on a host to
    successfully run the high level action ExploitRemoteServices.
    """
    def __init__(self, session: int, agent: str, ip_address: IPv4Address):
        super().__init__()
        self.ip_address = ip_address
        self.agent = agent
        self.session = session

    def sim_execute(self, state) -> Observation:
        # find session inside or close to the target subnet
        session = self.session
        #-----ADDED TO CHECK FOR BLOCKING (COPIED FROM CAGE-CHALLENGE4)
        if state.sessions.get(self.agent, {}).get(self.session, None) is None:
            #print(f"No active session for {self.agent} found.")
            return Observation(success=False)
        fromHost = state.sessions['Red'][self.session].host
        targetHost = state.ip_addresses[self.ip_address]
        if self.checkIfBlocked(state, fromHost, targetHost):
            #print(f"Traffic from {fromHost} to {targetHost} is blocked.")
            return Observation(success=False)
        #-----END OF ADDED
        #---ADDED TO CHECK FOR ISOLATED
        if self.checkIfIsolated(state, targetHost) or self.checkIfIsolated(state, fromHost):
            #print(f"{targetHost} is isolated.")
            return Observation(success=False)
        #-----END OF ADDED
        # run portscan on the target ip address from the selected session
        sub_action = Portscan(session=self.session, agent=self.agent, ip_address=self.ip_address, target_session=session)
        obs = sub_action.sim_execute(state)
        if str(self.ip_address) in obs.data:
            state.sessions[self.agent][self.session].clearports(self.ip_address)
            for proc in obs.data[str(self.ip_address)]["Processes"]:
                for conn in proc['Connections']:
                    port = conn["local_port"]
                    state.sessions[self.agent][self.session].addport(self.ip_address, port)

        return obs

    def __str__(self):
        return f"{self.__class__.__name__} {self.ip_address}"
