import datetime
from abc import ABC,abstractmethod
from .events import FillEvent, OrderEvent

class ExecutionHandler(ABC):
    """
    Executes Trades, takes Order event and produces Fill event
    """
    @abstractmethod
    def execute_order(self, event):
        """"
        Takes an order event, executes it and produces a Fill event

        Parameters:
        event - OrderEvent Object
        """
        raise NotImplementedError

class SimpleExecutionHandler(ExecutionHandler):
    """
    converts Order events in Fill Events, no slippage, latency. fees as bsp as Parameter.
    No Fill price, since Portfolio assumes Adj Close of current date as fill price
    """
    def __init__(self, bar, events, fee=0.0003):
        """"
        Parameters:
        bar - DataHandler Object, provides data information
        event - Queue of Event Objects
        """
        self.bar = bar
        self.events = events
        self.fees = fee

    def execute_order(self, event):

        if event.type == "ORDER":
            price = self.bar.get_latest_data(event.ticker)[0][5]
            quantity = event.quantity
            fill_event = FillEvent(datetime.datetime.now().timestamp(), event.ticker, event.direction,
                                    event.quantity, None, self.fees*price*quantity)

            self.events.put(fill_event)

        