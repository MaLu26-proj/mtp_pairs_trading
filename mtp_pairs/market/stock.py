import pandas as pd
import numpy as np
from . import returns as ana


class Stock:
    '''

    '''
    def __init__(self, data):
  
        self.data = data
        self.ticker = data['Ticker'].iloc[1]
        self.aclose = data['Adj Close']
        self.close = data['Close']
        self.pct_return = ana.get_returns(data['Adj Close'])
        self.log_return = ana.get_log_returns(data["Adj Close"])
        self.open = data['Open']
        self.volume = data['Volume']
        self.volume_change = data['Volume'].pct_change().fillna(0)
        self.index = data.index

    
    
    
    