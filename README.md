# CybORGView

This project, **CybORGView** accompanies the research paper titled: *CybORGView: An Interactive Interface for Visualizing Reinforcement Learning Agent Performance in Autonomous Cyber Operations*.

## Abstract

Autonomous Cyber Operations (ACO) increasingly leverage Reinforcement Learning (RL) to train agents capable of making effective decisions, where success is measured through a scalar reward signal. However, reliance on rewards alone obscure agent behaviour, which directly hinders development efficiency and reduces confidence in operational deployment. In this paper, we present CybORGView, the first visualization tool for ACO that provides full visibility to an agent's performance beyond abstract reward signals. CybORGView allows ACO practitioners to analyse action distributions, red activity, and policy convergence across entire training iterations in a concise, graphical format. Through our intuitive interface, developers can easily tune ACO agents, lowering the barrier of technical expertise required. This visibility facilitates more reliable agent development and evaluation, advancing the path toward practical ACO deployment.

## Setup

These are the setup instructions for creating a python virtual environment with the required dependencies to run CybORGView. If you do not wish to use a python virtual environment, you can skip step 3. If you do not have python it can be installed for free at https://www.python.org/downloads: 

1. Clone the CybORGView repository
   - *git clone https://github.com/Poly-AIvsAI/CybORGView.git*
2. Ensure you are inside the CybORGView repo
   - *cd CybORGView*
3. Create and activate a python virtual environment
   - *python -m venv cyborgViewEnv*
   - *./cyborgViewEnv/Scripts/Activate.ps1 (for Powershell)
     - *For cmd prompt: .\cyborgViewEnv\Scripts\activate.bat*
     - *For linux: *./cyborgViewEnv/Scripts/activate*
4. Installed the required packages using the provided requirements file
   - *python -m pip install -r requirements.txt*

## System Architecture

The directory structure of this repository is as follows:
* Agents contains custom implementations of DQN and PPO agents as well as a wrapper file for interfacing with the CybORG environment
* CybORG contains a slightly modified version of the CybORG Cage Challenge 2 environment (ref: https://github.com/cage-challenge/cage-challenge-2)
* cyborgview contains the global configurations for the django application
* cyborgviewapp contains the code and configurations for the django application
* static contains the external CSS and images for the application and this README

## System Usage
1. To run the application open a terminal and enter the following command (ensure you are in the CybORGView directory and that the virtual environment creatred in the setup described above is activated).
   - *python manage.py runserver*
   - Open a browser and navigate to http://localhost:8000

2. **Landing Page**. Upon navigating to the application, you will be presented with a landing page as seen below.  
    <div style="width:100%; text-align:left;">
        <img src="static/cyborgviewapp/images/LandingPage.png" 
                style="width:600px; height:350px; object-fit:contain;" />
    </div>
3. **Main Page**. After pressing continue on the landing page, you will be presented with a minimalistic interface as shown below. The navigation bar at the top will let you perform various actions. 
   <div style="width:100%; text-align:left;">
   <img src="static/cyborgviewapp/images/MainPage.png" 
        style="width:600px; height:350px; object-fit:contain;" />
    </div>
4. **Start Game Page**. You can initiate a new training run by selecting *Train* in the navigation bar. This will open an interface as shown below where you can set high-level parameters and the type of agent to train. All training is done in the CybORG Cage Challenge 2 environment (ref: https://github.com/cage-challenge/cage-challenge-2).
   <div style="width:100%; text-align:left;">
   <img src="static/cyborgviewapp/images/StartGame.png" 
        style="width:600px; height:350px; object-fit:contain;" />
    </div>
5. **View Past Games Page**. You can view previously completed runs by selecting *Analyze*. This shows the previous runs and their associated high-level parameters as shown above. You can select *Analyze Run* to view more details on a particular training iteration.
   <div style="width:100%; text-align:left;">
   <img src="static/cyborgviewapp/images/ViewPastGames.png" 
        style="width:600px; height:350px; object-fit:contain;" />
    </div>
6. **Analyze Page**. Once you have selected a run to analyze, you will be presented with the overview page shown below. This shows 3 plots: the top showing the performance of the agent across episodes, the bottom left showing the sequence of actions chosen by the blue agent in a particular episode and the bottom right showing the frequency of blue actions chosen in an episode. The episode to analyze and the type of graph can be configured through the interface.
   <div style="width:100%; text-align:left;">
   <img src="static/cyborgviewapp/images/AnalyzeGame.png" 
        style="width:600px; height:350px; object-fit:contain;" />
    </div>
7. **Step View Page**. From the *Analyze Page*, you have the option to perform a deeper per-timestep inspection by selecting *Step Mode* which opens the interface shown below. The top diagram shows the agent's perceived state of the network at a particular timestep and the bottom diagram shows the true state of the network at the same timestep. The reward for that timestep as well as the blue and red agent's last and next action are shown. You can easily adjust what to analyze by using the bottom sliders to select the episode and corresponding timestep.
   <div style="width:100%; text-align:left;">
   <img src="static/cyborgviewapp/images/StepView.png" 
        style="width:600px; height:350px; object-fit:contain;" />
    </div>

## License
This project is licensed under the MIT License