# Copyright DST Group. Licensed under the MIT license.
from CybORG.Shared import Observation
from CybORG.Shared import CybORGLogger
from CybORG.Simulator.State import State


class Action:
    #Method to check if the host is blocked
    def checkIfBlocked(self, state: State, hostname: str, targetHostName: str):
        if hostname in state.blocks and targetHostName in state.blocks[hostname]:
            return True
        return False
    #Method to check if host is isolated
    def checkIfIsolated(self, state: State, hostname: str):
        if hostname in state.isolateList:
            return True
        return False

    def sim_execute(self, state: State) -> Observation:
        raise NotImplementedError

    def emu_execute(self) -> Observation:
        raise NotImplementedError

    def __str__(self):
        return f"{self.__class__.__name__}"

    def get_params(self) -> dict:
        return {key:value for key, value in self.__dict__.items() if not key.startswith('__') and not callable(key)}

    @property
    def cost(self):
        return 0


class Sleep(Action):
    def sim_execute(self, state):
        return Observation()

    def emu_execute(self) -> Observation:
        return Observation()


class InvalidAction(Action):
    def __init__(self, action: Action):
        self.action = action

    def sim_execute(self, state):
        return Observation(success=False)

    def emu_execute(self) -> Observation:
        return Observation(success=False)

    @property
    def cost(self):
        return -0.1
