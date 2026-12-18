#Script that contains some analysis tools for TimeSeries data, e.g Returns, Filters stats etc
import numpy as np 
import pandas as pd

##### returns #####
"""
calculates several returns of Time Series/data
Parameters:
data - pandas Series/dataframe with DatetimeIndex
freq - frequency String e.g. "D" "5D" "M" etc.
"""
def get_returns(data):
    return data.pct_change().fillna(0)

def get_log_returns(data):
    return np.log(data).replace([-np.inf,np.inf], np.nan).diff().fillna(0)

def get_total_return(data, freq=None):
    if freq == None:
        return data.div(data[0]).sub(1)
    else:
        df = get_returns(data.resample(freq).first())
        return df.add(1).cumprod().sub(1)

def get_annual_returns(data):
    years = len(data)/252
    return (data.iloc[-1]/
            data.iloc[0])**(1/years)-1

##### filters #####
"""
calculates several filters on Time Series/data
Parameters:
data - pandas Series/dataframe
freq - frequency String e.g. "D" "5D" "M" etc.
window_size - int (different interpretation for mvg and ema)
min_periods - int
alpha - float between 0 and 1
"""

def get_mvg(data, window_size=20, min_periods=1, center=False):
        return data.rolling(window=window_size, min_periods=min_periods, center=center).mean()

def get_ema(data, window_size= None, alpha=None, adjust=False):
    #handle different combinations of arguments
    if alpha is None and window_size is None:
        raise ValueError("get_ema needs more Parameter")
    if alpha is not None and window_size is not None:
        n = 2/(window_size+1)
        if alpha != n:
            raise ValueError("alpha and window_size are not consistent")
    if alpha is None:
        alpha = 2/(window_size+1)
    if alpha ==1:
        return data
    if window_size is None:
        window_size = 2/alpha -1

    if adjust == False:    
        cum_weight = 1-(1-alpha)**(window_size+1)
        print(f"the weight of the last observation is {alpha}")
        print(f"after {window_size} days the cumulative weight is {cum_weight}")

        exponent_inv = np.arange(len(data))
        exponent = len(data)-1-exponent_inv
        alpha_vec = np.ones(len(data))*alpha
        alpha_vec[0] = 1
        factor = (1-alpha)**(exponent)

        df = data.mul(factor, axis=0).mul(alpha_vec, axis=0)
        return df.cumsum().div(factor, axis=0)

    if adjust==True:
        exponent_inv = np.arange(len(data))
        exponent = len(data)-1-exponent_inv
        alpha_vec = np.cumsum((1-alpha)**(exponent_inv))
        alpha_vec[0] = 1
        factor = (1-alpha)**exponent
    
        return data.mul(factor, axis=0).cumsum().div(factor, axis=0).div(alpha_vec, axis=0)

##### statistical metrics #####
"""
calculates several statistical metrics on Time Series/data
Parameters:
data - pandas Series/dataframe
freq - frequency String e.g. "D" "5D" "M" etc.
"""
def get_rolling_var(data, window_size=20, min_periods=1, center=False):
        return data.rolling(window=window_size, min_periods=min_periods, center=center).var()
