import numpy as np 
from abc import ABC,abstractmethod

class MonteCarlo(ABC):
    """
    Base Class for Montecarlo Simulations
    """
    @abstractmethod
    def simulate(self, sim=10000, limit=5000, info=False):
        """
        Monte Carlo simulation

        Args:
            sim (int) : number of simulations
            limit (int) : path length per simulation
            info (boolean) : prints information of the simulation

        """
        raise NotImplementedError


class HittingTimeAR1(MonteCarlo):
    """
    calculates the expected first hitting time of boundaries for an AR(1) process

    Args:
        lo (float) : lower barrier
        hi (float) : upper barrier
        start (float) : starting point of the simulation
        std_inv (float>0) : std of the innovations
        phi (1>float>-1) : AR coefficient
        seed (int) : random seed for reproductivity

    """
    def __init__(self, lo, hi, start, std_inv, phi, seed=2026):
        self.lo = lo #lower barrier
        self.hi = hi #upper barrier
        self.start = start #start point of the process
        self.std_inv = std_inv #std of the innovations
        self.phi = phi #AR(1) coefficient
        self.seed = seed # random seed for reproductivity

    def simulate(self, sim=10000, limit=5000, info=False):
        """
        Monte Carlo simulation for the first passage time of lo/hi. If a path does not hit the limits, its hitting time is set to the limit.

        Args:
            sim (int) : number of simulations
            limit (int) : path length per simulation
            info (boolean) : prints information of the simulation

        Returns:
            (float) : mean hitting time of the simulation
            (float) : standard error of the simulation
            (int) : number of no hittings in the simulation
            
        """
        if self.start<=self.lo or self.start>=self.hi:
            raise ValueError(f"start point is not in {(self.lo,self.hi)}")
        
        rng = np.random.default_rng(seed=self.seed)
        x = self.start*np.ones(sim)
        hits = []
        j = 1
        while j <= limit:
   
            rnd = rng.normal(0,self.std_inv,len(x))
            x = self.phi*x + rnd
            mask = ((x<=self.lo)|(x>=self.hi))
            new_hits = np.full(np.sum(mask),j)
            hits.append(new_hits)
            x = x[~mask]

            if len(x) == 0:
                break
            j = j+1

        no_hitting = len(x)
        no_hits = np.full(no_hitting,limit)
        hits.append(no_hits)
        hits = np.concatenate(hits)
        mc_mean = np.mean(hits)
        mc_std = np.std(hits,ddof=1)
        st_error = mc_std/np.sqrt(sim)
        
        if info:
            print(f"number of paths:{sim}, simulated time:{limit}, number of no hitting:{no_hitting}, " 
                   f"mean={mc_mean:.2e}, standard deviation={mc_std:.2e}, standard error={st_error:.2e}")

        return mc_mean,st_error,no_hitting


        