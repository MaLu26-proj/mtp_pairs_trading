from abc import ABC,abstractmethod
from mtp_pairs.backtest.events import SignalEvent
import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline
from statsmodels.tsa.ar_model import AutoReg

class Strategy(ABC):
    """
    Abstract base class for all strategies
    """
    @abstractmethod
    def calculate_signal(self,event):
        """
        calculates list of signals
        """
        raise NotImplementedError

    def generate_signal(self,events,status,beta,time_stamp,ticker,entry,exit,score):
        """
        generating a signal for a pairs trading strategy that allows for only one existing position.

        Args:
            events (EventQueue)
            status (int) : tracks the status of our strategy: 1 short spread // 0 non active // -1 long spread
            beta (float) : Regression coefficient 
            time_stamp (DateTimeIndex) : current time
            ticker (list of strings) : tickers must have same order as in cointegration realtion, i.e. ticker[0] is regressed variable
            entry (float) : entry level for trade
            exit (float) : exit level for trade
            score (float) : score triggers entry or exit

        Returns:
            status (int) : status update
        """
        if status ==1:
            if score <=exit:
                signal_01 = SignalEvent(time_stamp,ticker[0],"EXIT",1)
                signal_02 = SignalEvent(time_stamp,ticker[1],"EXIT",1)
                events.put(signal_01)
                events.put(signal_02)
                status = 0
        elif status ==-1:
            if score >= exit:
                signal_01 = SignalEvent(time_stamp,ticker[0],"EXIT",1)
                signal_02 = SignalEvent(time_stamp,ticker[1],"EXIT",1)
                events.put(signal_01)
                events.put(signal_02)
                status = 0
        elif status ==0:
            if score >= entry:
                #  short X_1 long beta*X_2
                signal_01 = SignalEvent(time_stamp,ticker[0],"SHORT",1/(1+beta))
                signal_02 = SignalEvent(time_stamp,ticker[1],"LONG", beta/(1+beta))
                events.put(signal_01)
                events.put(signal_02)
                status = 1
            elif score <= -entry:
                # long X_1 short beta*X_2
                signal_01 = SignalEvent(time_stamp,ticker[0],"LONG",1/(1+beta))
                signal_02 = SignalEvent(time_stamp,ticker[1],"SHORT", beta/(1+beta))
                events.put(signal_01)
                events.put(signal_02)
                status = -1

        return status
        
        
class MTPAutoRegOracle(Strategy):
    """
    Dynamic Minimum Total Profit (MTP) oracle trade entry on the spread of two cointegrated stocks.
    The simulated log Prices of two stocks are cointegrated with known and fixed intercept and coefficient. MTP assumes centered Cointegration error,
    i.e the intercept has to be included in the regression or it has to be 0.
    The simulated structure breaks in the AR(1) process (i.e. changes in the AR coefficient phi and the variance of the innovations) 
    are known an the MTP-Entry update is performed by the sigma scaling property/phi table of the MTP.
    The Signal is calculated on the close of every date. Refitting while there is a open position is allowed, so the Exit can be shifted.
    No Timestop or Stoploss.
    MTP can only handle abs(phi)<=0.95 so for abs(phi)>0.95 we set phi = sgn(phi)*0.95.

    Args:
        bar (DataHandlerObject)
        events (EventQueue)
        beta (float): Cointegration Coefficient
        mtp_table(Pandas Dataframe): Needs column "MTP_entry". Represents the optimal MTP-Entrys for differnt phi and sigma=1
        P (Pandas Dataframe): Needs column "phi" and "Conditional std" with DateTimeIndex. Represents the AR(1) Coefficient phi and the innovations std at any given time of the backtest
        S (Pandas Dataframe): Simulated spread

    """
    def __init__(self,bar,events,beta,mtp_table,P,S):
        self.bar = bar
        self.ticker = self.bar.ticker #tickers need same order as in cointegration relation, i.e. ticker[0] is regressed variable
        self.events = events
        self.beta = beta
        self.mtp_table = CubicSpline(mtp_table.index,mtp_table["MTP_entry"]) #Build spline form 1D dataframe, column = "MTP_entry". Phi gets clipped on[-0.95,0.95] 
        self.S = S
        self.P = P
        self.phi = P["phi"]
        self.sigma_cond = P["Conditional std"]
        self.status = 0 #tracks the status of our strategy: 1 short spread // 0 non active // -1 long spread


    def calculate_signal(self, event):
        if event.type == "MARKET":
           
            for ticker in self.ticker:
                time_stamp = self.bar.get_latest_data(ticker,N=1)[0][1]

            entry = self.mtp_table(np.clip(self.P.loc[time_stamp]["phi"], a_min = -0.95, a_max = 0.95))*self.P.loc[time_stamp]["sigma_1"]
            spread = self.S.loc[time_stamp]
            
            
            self.status = self.generate_signal(self.events,self.status,self.beta,time_stamp,self.ticker,entry,0,spread)


class NaiveMTPOracle(Strategy):
    """
    Naive Minimum Total Profit (MTP) oracle trade entry on the spread of two cointegrated stocks.
    The simulated log Prices of two stocks are cointegrated with known and fixed intercept and coefficient. MTP assumes centered Cointegration error,
    i.e the intercept has to be included in the regression or it has to be 0.
    MTP uses once at the beginning the true phi and std of the innovations of the AR(1) process. No refitting of these Parameters.
    The Signal is calculated on the close of every date.
    No Timestop or Stoploss.
    MTP can only handle abs(phi)<=0.95 so for abs(phi)>0.95 we set phi = sgn(phi)*0.95.

    Args:
        bar (DataHandlerObject)
        events (EventQueue)
        beta (float): Cointegration Coefficient
        sigma (float): std of the innovations of the AR(1) Process
        phi (float): AR(1) Coefficient phi
        mtp_table(Pandas Dataframe): Needs column "MTP_entry". Represents the optimal MTP-Entrys for differnt phi and sigma=1
        S (Pandas Dataframe): simulated spread


    """
    def __init__(self,bar,events,beta,sigma,phi,mtp_table,S):
        self.bar = bar
        self.ticker = self.bar.ticker #tickers must have same order as in cointegration realtion, i.e. ticker[0] is regressed variable
        self.events = events
        self.beta = beta
        self.mtp_table = CubicSpline(mtp_table.index,mtp_table["MTP_entry"]) #Build spline form 1D dataframe, column = "MTP_entry". Phi gets clipped on[-0.95,0.95] 
        self.sigma = sigma
        self.phi = phi
        self.S = S
        self.status = 0 #tracks the status of our strategy: 1 short spread // 0 non active // -1 long spread


    def calculate_signal(self, event):
        if event.type == "MARKET":
           
            for ticker in self.ticker:
                time_stamp = self.bar.get_latest_data(ticker,N=1)[0][1]

            entry = self.mtp_table(np.clip(self.phi, a_min = -0.95, a_max = 0.95))*self.sigma
            spread = self.S.loc[time_stamp]
            
            
            self.status = self.generate_signal(self.events,self.status,self.beta,time_stamp,self.ticker,entry,0,spread)




class MTPAutoReg(Strategy):
    """
    Dynamic Minimum Total Profit (MTP) trade entry on the spread of two cointegrated stocks. Refitting on a rolling window is possible,
    such that structure breaks can be detected.
    Assumes that log Prices of two stocks are cointegrated with known and fixed intercept and coefficient. MTP assumes centered Cointegration error,
    i.e the intercept has to be included in the regression.
    The spread is modelled as an AR(1) process. Refitting can handle structure breaks in the AR coefficient phi and the variance of the innovations.
    If The variance of the innovations or the AR coefficient phi change (refitted periodically),
    an MTP-entry update is performed by the sigma scaling property/phi table of the MTP.
    At the beginning, the current std of the innovations and the phi coeffivent of the AR(1) Process are known.
    We calculate our signal on the close of every date. No timestop or Stoploss.
    If the refit is not possible (abs(phi)>=1) the last fit is used.
    If MTP can only handle abs(phi)<=0.95 so for abs(phi) bigger the entry is handeled as abs(phi) was 0.95.

    Args:
        bar (DataHandlerObject)
        events (EventQueue)
        alpha (float): Intercept of Cointegration
        beta (float): Cointegration Coefficient
        phi (float): AR(1) Coefficient phi
        sigma (float): std of the innovations of the AR(1) Process
        hist_data (pandas Dataframe): Historical Data of the log Prices of the Stocks. Used for refitting
        refit_period (int): Period of refitting 
        rolling_window (int): Number of past datapoints included in refit
        mtp_table(Pandas Dataframe): Needs column "MTP_entry". Represents the optimal MTP-Entrys for differnt phi and sigma=1
        

    """
    def __init__(self,bar,events,alpha,beta,phi,sigma,hist_data,refit_period,rolling_window,
                mtp_table):
        self.bar = bar
        self.ticker = self.bar.ticker #tickers must have same order as in cointegration realtion, i.e. ticker[0] is regressed variable
        self.events = events
        self.alpha = alpha
        self.beta = beta
        self.hist_data = hist_data #dataframe with two columns in which there are the adj close prices of asset Y and X. Names need to be ticker name. 
        self.refit_period = refit_period
        self.rolling_window = rolling_window
        self.mtp_table = CubicSpline(mtp_table.index,mtp_table["MTP_entry"]) #Build spline form 1D dataframe, column = "MTP_entry". Phi gets clipped on[-0.95,0.95] 
        self.threshold = float(self.mtp_table(np.clip(phi, -0.95, 0.95))) * sigma  
        self.status = 0 #tracks the status of our strategy: 1 short spread // 0 non active // -1 long spread
        self.all_fits = [(phi,sigma,self.threshold,self.hist_data.index[-1])] #phi,sigma from fit before backtest, threshold is starting MTP_entry already sigma scaled

    def refit(self):
        #data preperation
        Y = pd.DataFrame([(t[1],t[5]) for t in self.bar.latest_ticker_data[self.ticker[0]]], columns=["Date", self.ticker[0]]).set_index("Date")
        X = pd.DataFrame([(t[1],t[5])  for t in self.bar.latest_ticker_data[self.ticker[1]]], columns=["Date", self.ticker[1]]).set_index("Date")
        data = pd.concat((Y,X),axis=1)
        n = self.rolling_window-len(data)
        if n<= 0:
            data = data.iloc[-n:,:]
        else:
            old_data = self.hist_data.iloc[-n:,:]
            data = pd.concat((old_data,data), axis=0)
        spread = (np.log(data.iloc[:,0]) - self.beta*np.log(data.iloc[:,1])-self.alpha).to_numpy()

        #model refit
        model = AutoReg(spread, lags=1, trend='n')
        res = model.fit()
        phi = np.asarray(res.params)[0]
        sigma = np.sqrt(res.sigma2)

        return phi,sigma

    def update(self,phi,sigma,time_stamp):
        if abs(phi)<1: 
            update = (phi,sigma,float(self.mtp_table(np.clip(phi,a_min=-0.95,a_max=0.95))*sigma),time_stamp)
            self.all_fits.append(update)
        else:
            print(f"at time {time_stamp} the refitted phi was {phi}. Hence the last update is used further")
            phi,sigma,entry,_ = self.all_fits[-1]
            self.all_fits.append((phi,sigma,entry,time_stamp))


    def calculate_signal(self, event):
        if event.type == "MARKET":
            new_close = []
            for ticker in self.ticker:
                new_close.append(self.bar.get_latest_data(ticker,N=1)[0][5])
                time_stamp = self.bar.get_latest_data(ticker,N=1)[0][1]
            
            spread = np.log(new_close[0])-self.beta*np.log(new_close[1])-self.alpha
            if (time_stamp-self.all_fits[-1][-1]).days >= self.refit_period:
                new_phi,new_sigma = self.refit()
                self.update(new_phi,new_sigma,time_stamp)

            self.status = self.generate_signal(self.events,self.status,self.beta,time_stamp,self.ticker,self.all_fits[-1][2],0,spread)
