import numpy as np 
from abc import ABC,abstractmethod
import pandas as pd

class Simulation(ABC):
    """
    base clase for Process Simulation
    """
    @abstractmethod
    def simulate(self,start_date, time=1208, seed=1234):
        """
        simulation of the process
        """
        raise NotImplementedError


class LogSpread(Simulation):
    """
    Simulation of two processes Y,X such that log(Y) and log(X) are cointegrated with fixed cointegration 
    parameters. Their spread follows an AR(1) process.
    To this end we simulate log(Y) as a random walk, i.e. Y as geometric BM, and derive the dynamics of X. If desired, 
    the spread can be modeled as a GARCH(1,1) model and the AR and GARCH terms vary over time. So the AR structure (phi,var)
    as well das the Garch structure (omega,arch,garch) are independent and flexible over time.
    Omega is equal to sigma_1**2*(1-arch-garch).

    Args:
        c_0 (float): starting point of log(Y)
        mu_0 (float): drift of log(Y)
        alpha (float): cointegration constant
        beta (float): cointegration coefficient
        phi (list of float): -1<phi<1 AR(1) coefficient. If list, at random time the Parameter will change randomly without replacement.
        sigma_0 (float>0) : of randomwalk log(Y)
        sigma_1 (list of float>0) : std of innovations in AR(1) process. 
        garch (list of tuple) : contains (arch,garch) terms. If list, at random time the Parameter will change randomly without replacement.
        garch_sim (boolean) : if True, innovations of the spread follow a GARCH(1,1) model. If False, innovations are i.i.d normal with mean 0 and variance sigma_1
        

    """
    def __init__(self, c_0, alpha, beta, phi,mu_0, sigma_0, sigma_1, garch=(0,0), garch_sim=False):
        self.c_0 = c_0
        self.alpha = alpha
        self.beta = beta
        self.phi = phi
        self.mu_0 = mu_0
        self.sigma_0 = sigma_0
        self.sigma_1 = sigma_1
        self.garch = garch
        self.garch_sim = garch_sim
    
    def simulate(self,start_date, time=1208, seed=1234):
        """

        Args:
            start_date (string): start date (YYYY-MM-DD)
            time (int): simulated time steps
            seed (int): Seed

        Returns:
            tuple: constucted processes X and Y as Dataframe, spread S as pandas Series
        """
        #get random seeds
        rng = np.random.default_rng(seed=seed)
        seed_0, seed_1, seed_2, seed_3, seed_4, seed_5 = rng.choice(9999,6).tolist()

        #simulate structure breaks in AR and GARCH
        dynamic_params = ["sigma_1","phi","garch"]
        seeds = [seed_3,seed_4,seed_5]
        dynamic={}
        for name,s in zip(dynamic_params,seeds):
            d = getattr(self,name)
            n = name+"_t"
            if isinstance(d,list):
                rng = np.random.default_rng(seed=s)
                idx = np.sort(rng.choice(np.arange(1,time), size= len(d)-1, replace=False))
                groups = np.searchsorted(idx,np.arange(time), side="right")
                dynamic[n] = np.array(rng.permutation(d))[groups]
            elif name == "garch":
                dynamic[n] = np.array([d for t in np.arange(0,time)])
            else:
                dynamic[n] = np.full(time,d)

        phi_t = dynamic["phi_t"]
        sigma_1_t =dynamic["sigma_1_t"]
        garch_t = dynamic["garch_t"]
            
        #log(Y)
        rng_0, rng_1, rng_2 = np.random.default_rng(seed=seed_0), np.random.default_rng(seed=seed_1), np.random.default_rng(seed=seed_2)
        eps_0 = rng_0.normal(loc=0, scale=self.sigma_0, size=time)
        fac = np.arange(1,time+1)
        Y_tilde = eps_0.cumsum() + self.mu_0*fac + self.c_0
        Y_tilde = np.insert(Y_tilde,0,self.c_0) #n=time+1 points since Y_0 is included
        Y = np.exp(Y_tilde)

        #calculate X with GARCH
        if self.garch_sim == True:
            stationarity = np.array([i+j for (i,j) in garch_t])
            if (stationarity>= 1).any():
                raise ValueError(f"Parameter sum arch+garch is bigger than one, GARCH assumption is viloated")
            else:
                omega = sigma_1_t**2*(1-stationarity)
                g_0= omega[0]/(1-stationarity[0])
                sig_0 = np.sqrt(g_0)
                sig_cond = [sig_0]
                eps = rng_1.normal(loc=0,scale=1,size=time)
                eps_1 = [sig_0*eps[-1]]
                for i,v in enumerate(eps[:-1]):
                    sig = np.sqrt(omega[i] + garch_t[i][0]*eps_1[i]**2+garch_t[i][1]*sig_0**2)
                    eps_1.append(sig*v)
                    sig_0 = sig
                    sig_cond.append(sig_0)
                eps_1 = np.array(eps_1)

        #calculate X without GARCH
        else:
            eps_1 = rng_1.normal(loc=0,scale=sigma_1_t,size=time)
        
        a = (Y_tilde[1:]-phi_t*Y_tilde[:-1]-self.alpha*(1-phi_t))/self.beta #n=time points
        #x_0 must be choosen from the stationary distribution of the spread
        x_0 = rng_2.normal(loc=(Y_tilde[0]-self.alpha)/self.beta, scale=sigma_1_t[0]/(self.beta*np.sqrt(1-phi_t[0]**2)))
        X_tilde=[x_0]
        for i in range(0,time):
            x = a[i]+phi_t[i]*X_tilde[i]- eps_1[i]/self.beta
            X_tilde.append(x)
        
        X_tilde = np.array(X_tilde)
        X = np.exp(X_tilde)
        S = Y_tilde-self.beta*X_tilde-self.alpha

        dt_idx = pd.date_range(start_date, periods=time+1, freq="B")
        X = pd.DataFrame({
            "Adj Close": X,
            "Ticker": "Asset_2"
        }, index=dt_idx)
        Y = pd.DataFrame({
            "Adj Close": Y,
            "Ticker": "Asset_1"
        }, index=dt_idx)
        S = pd.Series(S, index=dt_idx, name="Spread")
        if self.garch_sim == False:
                sig_cond = sigma_1_t
        P = pd.DataFrame({
            "phi" : phi_t,
            "sigma_1" : sigma_1_t,
            "Conditional std" : sig_cond
        }, index=dt_idx[1:])

        #get X,Y and the spread
        return Y,X,S,P

    def get_OHLCV_data(self,start_date, time=1208, seed=1234):
        """
        create Open High Low and volume. So far not used, so values dont matter
        """
        Y,X,_,_= self.simulate(start_date, time,seed)
        X["Close"] = X["Adj Close"]
        Y["Close"] = Y["Adj Close"]
        Y[["Open","High","Low","Volume"]] = 1
        X[["Open","High","Low","Volume"]] = 1
        Y = Y [["Open","High","Low","Close", "Adj Close","Volume", "Ticker"]]
        X = X [["Open","High","Low","Close","Adj Close","Volume", "Ticker"]]

        return Y,X


         






