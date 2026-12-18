from abc import ABC, abstractmethod
import pandas as pd
from .events import MarketEvent

class DataHandler(ABC):
    """
    Base class for DataHandler
    """
    @abstractmethod
    def get_latest_data(self, ticker, N=1):
        """
        returns latest N data points of ticker 
        """
        raise NotImplementedError

    @abstractmethod
    def update_data(self):
        """
        updates the queue with new market Event and pushes the data to the ticker
        """
        raise NotImplementedError


class MarketOHLCVDataHandler(DataHandler):
    """
    gets data from Market Object for tickers

    Args:
        events (Event Object)
        market (Market Object)
        ticker (list)
        start_date (string YYYY-MM-DD)
        end_date (string YYYY-MM-DD)
    """
    def __init__(self, events, market, ticker, start_date, end_date):
        self.events = events
        self.market = market
        self.ticker = ticker
        self.start_date = start_date
        self.end_date = end_date

        self.ticker_data = {} #dict. of df, key is ticker name
        self.latest_ticker_data = {} #dict. of list of tuple, key is ticker name
        self.continue_backtest = True

        self.read_market()

    def read_market(self):
        """
        reads the data for tickers from the market object and safes it in self.ticker_data
        data should be examined in adavance (e.g. missig/double entrys/NaN, common index etc)
        """
        for ticker in self.ticker:
            self.ticker_data[ticker] = self.market.get_asset(ticker).data.loc[self.start_date:self.end_date,:]
            self.latest_ticker_data[ticker] = []
            self.ticker_data[ticker] = self.ticker_data[ticker].iterrows()

    def get_new_data(self, ticker):
        """
        takes next data from iterator
        """
        time, value = next(self.ticker_data[ticker])
        return tuple([ticker, time, value["Open"], value['High'], value['Low'], 
                         value['Adj Close'], value['Volume'] ])

    def get_latest_data(self, ticker, N=1):
        try:
            latest_data = self.latest_ticker_data[ticker]
        except KeyError:
            print(f"{ticker} data not available")
        else:
            return latest_data[-N:]

    def update_data(self):
        for ticker in self.ticker:
            try:
                new_data = self.get_new_data(ticker)
            except StopIteration:
                print(f"for {ticker} no more data available")
                self.continue_backtest = False
                return
            else:
                if new_data is not None:
                    self.latest_ticker_data[ticker].append(new_data)

        self.events.put(MarketEvent())
        


        

    


    
