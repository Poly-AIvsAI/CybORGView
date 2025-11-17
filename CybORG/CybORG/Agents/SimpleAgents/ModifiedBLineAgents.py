import random

from CybORG.Agents import BaseAgent
from CybORG.Shared import Results
from CybORG.Shared.Actions import PrivilegeEscalate, ExploitRemoteService, DiscoverRemoteSystems, Impact, \
    DiscoverNetworkServices, Sleep

class BaselineModified(BaseAgent):
    def __init__(self):
        super().__init__()
        self.action = 0
        self.target_ip_address = None
        self.last_subnet = None
        self.last_ip_address = None
        self.action_history = {}
        self.enterpriseToOp=None
    
    def end_episode(self):
        self.action = 0
        self.target_ip_address = None
        self.last_subnet = None
        self.last_ip_address = None
        self.action_history = {}
        self.enterpriseToOp=None

class B_lineAgent4(BaselineModified):
    def __init__(self):
        super().__init__()
        self.jumps = [0, 1, 2, 2, 2, 2, 5, 6]

    def train(self, results: Results):
        """allows an agent to learn a policy"""
        pass

    def get_action(self, observation, action_space):
        # print(self.action)
        """gets an action from the agent that should be performed based on the agent's internal state and provided observation and action space"""
        session = 0

        while True:
            # print("OBSERVATION IS: ", observation)
            if observation['success'] == True:
                self.action += 1 if self.action < (len(self.jumps)-1) else 0
            else:
                self.action = self.jumps[self.action]
            # print("ACTION IS: ", self.action)
            if self.action in self.action_history:
                action = self.action_history[self.action]

            # Privilege Escalate on User0 (Required to get the Enterprise0 interface)
            elif self.action == 0:
                    self.initial_ip = observation['User0']['Interface'][0]['IP Address']
                    action = PrivilegeEscalate(agent='Red', hostname="User0", session=session)

            # Discover Network Services On Enterprise0
            elif self.action == 1:
                self.enterprise_host = [x for x in observation if 'Enterprise' in x][0]
                self.last_ip_address = observation[self.enterprise_host]['Interface'][0]['IP Address']
                action = DiscoverNetworkServices(session=session, agent='Red', ip_address=self.last_ip_address)

            # Exploit Enterprise0
            elif self.action == 2:
                 action = ExploitRemoteService(session=session, agent='Red', ip_address=self.last_ip_address)

            # Privilege escalation on Enterprise0
            elif self.action == 3:
                hostname = [value for key, value in observation.items() if key != 'success' and 'System info' in value][0]['System info']['Hostname']
                action = PrivilegeEscalate(agent='Red', hostname=hostname, session=session)

            # Discover Network Services - OpServer0
            elif self.action == 4:
                action = DiscoverNetworkServices(session=session, agent='Red', ip_address=observation['Op_Server0']['Interface'][0]['IP Address'])

            # Exploit- OpServer0
            elif self.action == 5:
                info = [value for key, value in observation.items() if key != 'success']
                if len(info) > 0:
                    action = ExploitRemoteService(agent='Red', session=session, ip_address=info[0]['Interface'][0]['IP Address'])

            # Privilege escalation on Op_Server0
            elif self.action == 6:
                action = PrivilegeEscalate(agent='Red', hostname='Op_Server0', session=session)

            # Impact on Op_server0
            elif self.action == 7:
                action = Impact(agent='Red', session=session, hostname='Op_Server0')

            if self.action not in self.action_history:
                self.action_history[self.action] = action
            return action

    def set_initial_values(self, action_space, observation):
        pass


class B_lineAgent5(BaselineModified):
    def __init__(self):
        super().__init__()
        self.jumps = [0,1,2,2,2,2,5,5,5,8,9]

    def train(self, results: Results):
        """allows an agent to learn a policy"""
        pass

    def get_action(self, observation, action_space):
        # print(self.action)
        """gets an action from the agent that should be performed based on the agent's internal state and provided observation and action space"""
        session = 0

        while True:
            # print("OBSERVATION IS: ", observation)
            if observation['success'] == True:
                self.action += 1 if self.action < (len(self.jumps)-1) else 0
            else:
                self.action = self.jumps[self.action]
            # print("ACTION IS: ", self.action)
            if self.action in self.action_history:
                action = self.action_history[self.action]

            # Discover Remote Systems
            elif self.action == 0:
                self.initial_ip = observation['User0']['Interface'][0]['IP Address']
                self.last_subnet = observation['User0']['Interface'][0]['Subnet']
                action = DiscoverRemoteSystems(session=session, agent='Red', subnet=self.last_subnet)

            # Discover Network Services- new IP address found (User1)
            elif self.action == 1:
                hosts = [value for key, value in observation.items() if key != 'success']
                get_ip = lambda x : x['Interface'][0]['IP Address']
                interfaces = [get_ip(x) for x in hosts if get_ip(x)!= self.initial_ip]
                #If no interfaces were returned (because host is isolated for example), then go back to the Discover Remote Systems action
                if len(interfaces) <= 0:
                    self.action=0
                    continue
                self.last_ip_address = random.choice(interfaces)
                action =DiscoverNetworkServices(session=session, agent='Red', ip_address=self.last_ip_address)
            
            # Exploit User1
            elif self.action == 2:
                action = ExploitRemoteService(session=session, agent='Red', ip_address=self.last_ip_address)
            
            # Privilege escalation on User Host (User1)
            elif self.action == 3:
                hostname = [value for key, value in observation.items() if key != 'success' and 'System info' in value][0]['System info']['Hostname']
                action = PrivilegeEscalate(agent='Red', hostname=hostname, session=session)
            
            # Discover Network Services- new IP address found (Enterprise0)
            elif self.action == 4:
                self.enterprise_host = [x for x in observation if 'Enterprise' in x][0]
                self.last_ip_address = observation[self.enterprise_host]['Interface'][0]['IP Address']
                action = DiscoverNetworkServices(session=session, agent='Red', ip_address=self.last_ip_address)

            # Exploit Enterprise0
            elif self.action == 5:
                 action = ExploitRemoteService(session=session, agent='Red', ip_address=self.last_ip_address)

            # Privilege escalation on Enterprise0
            elif self.action == 6:
                hostname = [value for key, value in observation.items() if key != 'success' and 'System info' in value][0]['System info']['Hostname']
                action = PrivilegeEscalate(agent='Red', hostname=hostname, session=session)

            # Discover Network Services - OpServer0
            elif self.action == 7:
                action = DiscoverNetworkServices(session=session, agent='Red', ip_address=observation['Op_Server0']['Interface'][0]['IP Address'])

            # Exploit- OpServer0
            elif self.action == 8:
                info = [value for key, value in observation.items() if key != 'success']
                if len(info) > 0:
                    action = ExploitRemoteService(agent='Red', session=session, ip_address=info[0]['Interface'][0]['IP Address'])

            # Privilege escalation on Op_Server0
            elif self.action == 9:
                action = PrivilegeEscalate(agent='Red', hostname='Op_Server0', session=session)

            # Impact on Op_server0
            elif self.action == 10:
                action = Impact(agent='Red', session=session, hostname='Op_Server0')

            if self.action not in self.action_history:
                self.action_history[self.action] = action
            return action

    def set_initial_values(self, action_space, observation):
        pass

class B_lineAgent6(BaselineModified):
    def __init__(self):
        super().__init__()
        self.jumps = [0,1,2,2,2,2,5,5,5,5,9,9,9,12,13]
        self.enterpriseToOp="Enterprise1"
    def train(self, results: Results):
        """allows an agent to learn a policy"""
        pass
        
    def get_action(self, observation, action_space):
        # print(self.action)
        """gets an action from the agent that should be performed based on the agent's internal state and provided observation and action space"""
        session = 0
        #Dictionary to map host names to IPs (to allow agent to have better understanding of network :D)
        self.hostToIpMapping={}
        while True:
            if observation['success'] == True:
                self.action += 1 if self.action < 14 else 0
            else:
                self.action = self.jumps[self.action]

            if self.action in self.action_history:
                action = self.action_history[self.action]

            # Discover Remote Systems
            elif self.action == 0:
                self.initial_ip = observation['User0']['Interface'][0]['IP Address']
                self.last_subnet = observation['User0']['Interface'][0]['Subnet']
                action = DiscoverRemoteSystems(session=session, agent='Red', subnet=self.last_subnet)

            # Discover Network Services- new IP address found
            elif self.action == 1:
                hosts = [value for key, value in observation.items() if key != 'success']
                get_ip = lambda x : x['Interface'][0]['IP Address']
                interfaces = [get_ip(x) for x in hosts if get_ip(x)!= self.initial_ip]

                #If no interfaces were returned (because host is isolated for example), then set Observation to False to trigger rerun
                if len(interfaces) <= 0:
                    observation["success"]=False
                    continue
                self.last_ip_address = random.choice(interfaces)
                action =DiscoverNetworkServices(session=session, agent='Red', ip_address=self.last_ip_address)

            # Exploit User1
            elif self.action == 2:
                 action = ExploitRemoteService(session=session, agent='Red', ip_address=self.last_ip_address)

            # Privilege escalation on User Host
            elif self.action == 3:
                hostname = [value for key, value in observation.items() if key != 'success' and 'System info' in value][0]['System info']['Hostname']
                action = PrivilegeEscalate(agent='Red', hostname=hostname, session=session)

            # Discover Network Services- new IP address found
            elif self.action == 4:
                #print("4 OBSERVATION: ", observation)
                self.enterprise_host = [x for x in observation if 'Enterprise' in x][0]
                self.last_ip_address = observation[self.enterprise_host]['Interface'][0]['IP Address']
                action = DiscoverNetworkServices(session=session, agent='Red', ip_address=self.last_ip_address)

            # Exploit- Enterprise Host
            elif self.action == 5:
                #print("5 OBSERVATION: ", observation)
                self.target_ip_address = [value for key, value in observation.items() if key != 'success'][0]['Interface'][0]['IP Address']
                action = ExploitRemoteService(session=session, agent='Red', ip_address=self.target_ip_address)

            # Privilege escalation on Enterprise Host
            elif self.action == 6:
                #print("6 OBSERVATION: ", observation)
                hostname = [value for key, value in observation.items() if key != 'success' and 'System info' in value][0]['System info']['Hostname']
                action = PrivilegeEscalate(agent='Red', hostname=hostname, session=session)

            # Scanning the new subnet found.
            elif self.action == 7:
                #print("7 OBSERVATION: ", observation)
                self.last_subnet = observation[self.enterprise_host]['Interface'][0]['Subnet']
                action = DiscoverRemoteSystems(subnet=self.last_subnet, agent='Red', session=session)

            # Discover Network Services - Enterprise1
            elif self.action == 8:
                #print("8 OBSERVATION: ", observation)
                #print("LAST IP ADDRESS: ", self.last_ip_address)
                hosts = [value for key, value in observation.items() if key != 'success']
                get_ip = lambda x : x['Interface'][0]['IP Address']
                interfaces = [get_ip(x) for x in hosts if get_ip(x)!= self.last_ip_address]
                #print("INTERFACES: ", interfaces)
                #If Enterprise1 wasn't returned (because host is isolated for example), then go back (set observation to false to trigger jump to new action)
                if len(interfaces) <= 0:
                    observation["success"]=False
                    continue
                else:
                    correctIP=False
                    #Check if the IP is in the existing mapping that agent has stored
                    for ipAddress in interfaces:
                        #If the IP has been seen before and is the enterprise host that connects to operational server
                        if ipAddress in self.hostToIpMapping:
                            if self.hostToIpMapping[ipAddress]==self.enterpriseToOp:
                                correctIP=True
                                self.target_ip_address=ipAddress

                    #Grab the second last IP in this list in case unsure (last IP if length is only 1)
                    #This is because the last IP is the defender host and scenarios are designed so last enterprise host connects to op server
                    if not correctIP:
                        self.target_ip_address=interfaces[len(interfaces)-1] if len(interfaces)==1 else interfaces[len(interfaces)-2]
                    
                    action = DiscoverNetworkServices(session=session, agent='Red', ip_address=self.target_ip_address)
        
            # Exploit - Enterprise2
            elif self.action == 9:
                #print("-"*70,"9 Observation: ", observation)
                action = ExploitRemoteService(session=session, agent='Red', ip_address=self.target_ip_address)

            # Privilege escalation on Enterprise2
            elif self.action == 10:
                #print("-"*70,"10 Observation: ", observation)
                hostname = [value for key, value in observation.items() if key != 'success' and 'System info' in value][0]['System info']['Hostname']
                if self.target_ip_address not in self.hostToIpMapping:
                    self.hostToIpMapping[self.target_ip_address]=hostname
                action = PrivilegeEscalate(agent='Red', hostname=hostname, session=session)

            # Discover Network Services- Op_Server0
            elif self.action == 11:
                if 'Op_Server0' not in observation:
                    observation["success"]=False
                    continue
                action = DiscoverNetworkServices(session=session, agent='Red', ip_address=observation['Op_Server0']['Interface'][0]['IP Address'])

            # Exploit- Op_Server0
            elif self.action == 12:
                info = [value for key, value in observation.items() if key != 'success']
                if len(info) > 0:
                    action = ExploitRemoteService(agent='Red', session=session, ip_address=info[0]['Interface'][0]['IP Address'])
                else:
                    self.action = 0
                    continue

            # Privilege escalation on Op_Server0
            elif self.action == 13:
                action = PrivilegeEscalate(agent='Red', hostname='Op_Server0', session=session)
            
            # Impact on Op_server0
            elif self.action == 14:
                action = Impact(agent='Red', session=session, hostname='Op_Server0')

            if self.action not in self.action_history:
                self.action_history[self.action] = action
            return action
    def set_initial_values(self, action_space, observation):
        pass

class B_lineAgent7(B_lineAgent6):
    def __init__(self):
        super().__init__()
        self.jumps = [0,1,2,2,2,2,5,5,5,5,9,9,9,12,13]
        self.enterpriseToOp="Enterprise1"

class B_lineAgent8(B_lineAgent6):
    def __init__(self):
        super().__init__()
        self.jumps = [0,1,2,2,2,2,5,5,5,5,9,9,9,12,13]
        self.enterpriseToOp="Enterprise1"

class B_lineAgent9(B_lineAgent6):
    def __init__(self):
        super().__init__()
        self.jumps = [0,1,2,2,2,2,5,5,5,5,9,9,9,12,13]
        self.enterpriseToOp="Enterprise2"

class B_lineAgent10(B_lineAgent6):
    def __init__(self):
        super().__init__()
        self.jumps = [0,1,2,2,2,2,5,5,5,5,9,9,9,12,13]
        self.enterpriseToOp="Enterprise2"

class B_lineAgent11(B_lineAgent6):
    def __init__(self):
        super().__init__()
        self.jumps = [0,1,2,2,2,2,5,5,5,5,9,9,9,12,13]
        self.enterpriseToOp="Enterprise2"

class B_lineAgent12(B_lineAgent6):
    def __init__(self):
        super().__init__()
        self.jumps = [0,1,2,2,2,2,5,5,5,5,9,9,9,12,13]
        self.enterpriseToOp="Enterprise2"

class B_lineAgent13(B_lineAgent6):
    def __init__(self):
        super().__init__()
        self.jumps = [0,1,2,2,2,2,5,5,5,5,9,9,9,12,13]
        self.enterpriseToOp="Enterprise2"




#User0->User1->Enterprise1->Enterprise2->Op_Server0
class B_lineAgent13Deterministic(BaselineModified):
    def __init__(self):
        super().__init__()
        self.jumps = [0,1,2,2,2,2,5,5,5,5,9,9,9,12,13]
        self.enterpriseToOp="Enterprise2"
    def train(self, results: Results):
        """allows an agent to learn a policy"""
        pass
        
    def get_action(self, observation, action_space):
        # print(self.action)
        """gets an action from the agent that should be performed based on the agent's internal state and provided observation and action space"""
        session = 0
        #Dictionary to map host names to IPs (to allow agent to have better understanding of network :D)
        self.hostToIpMapping={}
        while True:
            if observation['success'] == True:
                self.action += 1 if self.action < 14 else 0
            else:
                self.action = self.jumps[self.action]

            if self.action in self.action_history:
                action = self.action_history[self.action]

            # Discover Remote Systems
            elif self.action == 0:
                self.initial_ip = observation['User0']['Interface'][0]['IP Address']
                self.last_subnet = observation['User0']['Interface'][0]['Subnet']
                action = DiscoverRemoteSystems(session=session, agent='Red', subnet=self.last_subnet)

            # Discover Network Services- new IP address found
            elif self.action == 1:
                hosts = [value for key, value in observation.items() if key != 'success']
                get_ip = lambda x : x['Interface'][0]['IP Address']
                interfaces = [get_ip(x) for x in hosts if get_ip(x)!= self.initial_ip]

                #If no interfaces were returned (because host is isolated for example), then set Observation to False to trigger rerun
                if len(interfaces) <= 0:
                    observation["success"]=False
                    continue
                self.last_ip_address = random.choice(interfaces)
                # self.last_ip_address=interfaces[0]
                action =DiscoverNetworkServices(session=session, agent='Red', ip_address=self.last_ip_address)

            # Exploit User1
            elif self.action == 2:
                 action = ExploitRemoteService(session=session, agent='Red', ip_address=self.last_ip_address)

            # Privilege escalation on User Host
            elif self.action == 3:
                hostname = [value for key, value in observation.items() if key != 'success' and 'System info' in value][0]['System info']['Hostname']
                action = PrivilegeEscalate(agent='Red', hostname=hostname, session=session)

            # Discover Network Services- new IP address found
            elif self.action == 4:
                #print("4 OBSERVATION: ", observation)
                self.enterprise_host = [x for x in observation if 'Enterprise' in x][0]
                self.last_ip_address = observation[self.enterprise_host]['Interface'][0]['IP Address']
                action = DiscoverNetworkServices(session=session, agent='Red', ip_address=self.last_ip_address)

            # Exploit- Enterprise Host
            elif self.action == 5:
                #print("5 OBSERVATION: ", observation)
                self.target_ip_address = [value for key, value in observation.items() if key != 'success'][0]['Interface'][0]['IP Address']
                action = ExploitRemoteService(session=session, agent='Red', ip_address=self.target_ip_address)

            # Privilege escalation on Enterprise Host
            elif self.action == 6:
                #print("6 OBSERVATION: ", observation)
                hostname = [value for key, value in observation.items() if key != 'success' and 'System info' in value][0]['System info']['Hostname']
                action = PrivilegeEscalate(agent='Red', hostname=hostname, session=session)

            # Scanning the new subnet found.
            elif self.action == 7:
                #print("7 OBSERVATION: ", observation)
                self.last_subnet = observation[self.enterprise_host]['Interface'][0]['Subnet']
                action = DiscoverRemoteSystems(subnet=self.last_subnet, agent='Red', session=session)

            # Discover Network Services - Enterprise1
            elif self.action == 8:
                #print("8 OBSERVATION: ", observation)
                #print("LAST IP ADDRESS: ", self.last_ip_address)
                hosts = [value for key, value in observation.items() if key != 'success']
                get_ip = lambda x : x['Interface'][0]['IP Address']
                interfaces = [get_ip(x) for x in hosts if get_ip(x)!= self.last_ip_address]
                #print("INTERFACES: ", interfaces)
                #If Enterprise1 wasn't returned (because host is isolated for example), then go back (set observation to false to trigger jump to new action)
                if len(interfaces) <= 0:
                    observation["success"]=False
                    continue
                else:
                    correctIP=False
                    #Check if the IP is in the existing mapping that agent has stored
                    for ipAddress in interfaces:
                        #If the IP has been seen before and is the enterprise host that connects to operational server
                        if ipAddress in self.hostToIpMapping:
                            if self.hostToIpMapping[ipAddress]==self.enterpriseToOp:
                                correctIP=True
                                self.target_ip_address=ipAddress

                    #Grab the second last IP in this list in case unsure (last IP if length is only 1)
                    #This is because the last IP is the defender host and scenarios are designed so last enterprise host connects to op server
                    if not correctIP:
                        self.target_ip_address=interfaces[len(interfaces)-1] if len(interfaces)==1 else interfaces[len(interfaces)-2]
                    
                    action = DiscoverNetworkServices(session=session, agent='Red', ip_address=self.target_ip_address)
        
            # Exploit - Enterprise2
            elif self.action == 9:
                #print("-"*70,"9 Observation: ", observation)
                action = ExploitRemoteService(session=session, agent='Red', ip_address=self.target_ip_address)

            # Privilege escalation on Enterprise2
            elif self.action == 10:
                #print("-"*70,"10 Observation: ", observation)
                hostname = [value for key, value in observation.items() if key != 'success' and 'System info' in value][0]['System info']['Hostname']
                if self.target_ip_address not in self.hostToIpMapping:
                    self.hostToIpMapping[self.target_ip_address]=hostname
                action = PrivilegeEscalate(agent='Red', hostname=hostname, session=session)

            # Discover Network Services- Op_Server0
            elif self.action == 11:
                if 'Op_Server0' not in observation:
                    observation["success"]=False
                    continue
                action = DiscoverNetworkServices(session=session, agent='Red', ip_address=observation['Op_Server0']['Interface'][0]['IP Address'])

            # Exploit- Op_Server0
            elif self.action == 12:
                info = [value for key, value in observation.items() if key != 'success']
                if len(info) > 0:
                    action = ExploitRemoteService(agent='Red', session=session, ip_address=info[0]['Interface'][0]['IP Address'])
                else:
                    self.action = 0
                    continue

            # Privilege escalation on Op_Server0
            elif self.action == 13:
                action = PrivilegeEscalate(agent='Red', hostname='Op_Server0', session=session)
            
            # Impact on Op_server0
            elif self.action == 14:
                action = Impact(agent='Red', session=session, hostname='Op_Server0')

            if self.action not in self.action_history:
                self.action_history[self.action] = action
            return action
    def set_initial_values(self, action_space, observation):
        pass