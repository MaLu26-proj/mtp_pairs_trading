

class Event():
    """
    interface for all events
    """
    pass

class MarketEvent(Event):
    """
    New data update, sent to Strategy
    """
    def __init__(self):
        self.type ="MARKET"

class SignalEvent(Event):
    """
    triggerd by market event Strategy generates signal event, sent to Portfolio
    """
    def __init__(self, timestamp, ticker, signal_type, strength=1.0):
        self.type = "SIGNAL"
        self.timestamp = timestamp
        self.ticker = ticker
        self.signal_type = signal_type #'LONG' 'SHORT' 'EXIT'
        self.strength = strength # ratio of cash invested by strategy

class OrderEvent(Event):
    """
    triggerred by signal event Portfolio generates order event, sent to executionsystem
    """
    def __init__(self, ticker, order_type, direction, quantity, price):
        self.type = "ORDER"
        self.ticker = ticker
        self.order_type =order_type
        self.direction = direction #'LONG' 'SHORT'
        self.quantity = quantity
        self.price = price

class FillEvent(Event):
    """
    triggered by order event Portfolio generates fill event, portfolio gets updated 
    """
    def __init__(self, timestamp, ticker, direction, quantity, price, fees):
        self.type = "FILL"
        self.timestamp = timestamp
        self.ticker = ticker
        self.direction = direction #'LONG' 'SHORT'
        self.quantity = quantity
        self.price = price
        self.fees = fees


        
        


    