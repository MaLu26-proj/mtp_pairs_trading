from abc import ABC, abstractmethod
import pandas as pd 
from .events import OrderEvent

class Portfolio(ABC):
    """
    meta class for portfolio
    """
    @abstractmethod
    def update_signal(self, event):
        """
        creates order event from signal event
        """
        raise NotImplementedError

    @abstractmethod
    def update_fill(self, event):
        """
        updates portfolio after receiving fill event
        """
        raise NotImplementedError


class NaivePortfolio(Portfolio):
    """
    naive portfolio Manager that reiceives Signal and fill events und creates order
    events, no margin, no borrow fees, no risk management. 
    signal calculation and Price for trades is always Adj Close frome the same date,  so far no Limit order
    All cash is invested in Order, only adequat for backtesting one single strategy
    """        
    def __init__(self, bars, events, start_date, initial_capital=10000):
        self.bar = bars
        self.events = events
        self.start_date =  pd.Timestamp(start_date)
        self.initial_capital = initial_capital
        self.tickers = self.bar.ticker

        self.curr_positions = dict((k,v) for (k,v) in [(ticker,0) for ticker 
                                                       in self.tickers]) #dict of tuples
        self.all_positions = self.construct_all_positions() #list of dict of tuples
        self.curr_holdings = self.construct_curr_holdings()
        self.all_holdings = self.construct_all_holdings()

    def construct_all_positions(self):
        """
        creates list of dict representing all positions
        over time starting at start_time
        """
        d = dict((k,v) for (k,v) in [(ticker,0) for ticker in self.tickers])
        d["time"] = self.start_date
        return [d]

    def construct_curr_holdings(self):
        """
        creates dict of current holdings across all symbols
        """
        d = dict((k,v) for (k,v) in [(ticker,0) for ticker in self.tickers])
        d["cash"] = self.initial_capital
        d["fees"] = 0
        d["total"] = self.initial_capital
        return d

    def construct_all_holdings(self):
        """
        creates list of dicts representing all holdings
        over time starting at start_date
        """
        d = dict((k,v) for (k,v) in [(ticker,0) for ticker in self.tickers])
        d["time"] = self.start_date
        d["cash"] = self.initial_capital
        d["fees"] = 0
        d["total"] = self.initial_capital
        return [d]

    def update_market(self):
        """
        after receiving fill event and updating curr_positions and
        curr_holdings, all_positions and all_holdings get updated
        """

        #Update all_positions
        bars = {}
        for ticker in self.tickers:
            bars[ticker] = self.bar.get_latest_data(ticker, N=1)

        dp = dict((k,v) for (k,v) in [(ticker,0) for ticker in self.tickers])
        dp["time"] = bars[self.tickers[0]][0][1]

        for ticker in self.tickers:
            dp[ticker] = self.curr_positions[ticker]

        self.all_positions.append(dp)

        #update all_holdings

        dh = dict((k,v) for (k,v) in [(ticker,0) for ticker in self.tickers])
        dh["time"] = bars[self.tickers[0]][0][1]
        dh["cash"] = self.curr_holdings["cash"]
        dh["fees"] = self.curr_holdings["fees"]
        dh["total"] = self.curr_holdings["cash"]

        for ticker in self.tickers:
            value = self.curr_positions[ticker]*bars[ticker][0][5]
            dh[ticker] = value
            dh["total"] += value

        self.all_holdings.append(dh)

    def update_positions_from_fill(self,fill):
        """
        updates the current position according to fill order

        Parameters:
        fill - FillEvent Object
        """

        fill_dir = 0
        if fill.direction == "LONG":
            fill_dir = 1
        if fill.direction == "SHORT":
            fill_dir = -1

        self.curr_positions[fill.ticker] += fill_dir*fill.quantity

    def update_holdings_from_fill(self,fill):
        """
        updates the current holdings according to fill event
        
        Parameters:
        fill - FillEvent Object
        """
        fill_dir = 0 
        if fill.direction == "LONG":
            fill_dir = 1
        if fill.direction == "SHORT":
            fill_dir = -1
        fill_price = self.bar.get_latest_data(fill.ticker)[0][5]

        fill_cost = fill_dir*fill_price*fill.quantity
        self.curr_holdings[fill.ticker] += fill_cost
        self.curr_holdings["fees"]+=fill.fees
        self.curr_holdings["cash"]-=fill_cost+fill.fees
        self.curr_holdings["total"]-= fill.fees


    def update_fill(self,event):
        if event.type == "FILL":
            self.update_positions_from_fill(event)
            self.update_holdings_from_fill(event)

    def generate_naive_order(self, signal):
        """
        creates order Event, Long and short only if there is no open position
        

        Parameters:
        signal - SignalEvent Object
        """

        order = None 
        ticker = signal.ticker
        signal_type = signal.signal_type
        stength = signal.strength

        curr_price = self.bar.get_latest_data(ticker,N=1)[0][5]
        curr_total = self.all_holdings[-1]["total"]
        mkt_quantity = round(stength*curr_total/curr_price,4)
        curr_quantity = self.curr_positions[ticker]
        order_type = "MKT"

        if signal_type == "LONG" and curr_quantity == 0:
            order = OrderEvent(ticker, order_type, "LONG", mkt_quantity, None)
        if signal_type == "SHORT" and curr_quantity == 0:
            order = OrderEvent(ticker, order_type, "SHORT", mkt_quantity, None)

        if signal_type == "EXIT" and curr_quantity > 0:
            order = OrderEvent(ticker, order_type, "SHORT", curr_quantity, None)
        if signal_type == "EXIT" and curr_quantity < 0:
            order = OrderEvent(ticker, order_type, "LONG", abs(curr_quantity), None)

        return order

    def update_signal(self, event):
        if event.type == "SIGNAL":
            order_event = self.generate_naive_order(event)
            if order_event is not None:
                self.events.put(order_event)


    


        

        