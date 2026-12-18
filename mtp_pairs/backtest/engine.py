import queue
import time
from .events import MarketEvent,SignalEvent,OrderEvent,FillEvent


class EventDrivenBacktester():
    def __init__(self, data_handler, market, ticker, strategy, portfolio, execution_handler, performance_report,
                 start_date, end_date, verbose=True ):
        self.data_handler = data_handler
        self.market = market
        self.ticker = ticker
        self.strategy = strategy
        self.portfolio = portfolio
        self.execution_handler = execution_handler
        self.performance_report = performance_report
        self.start_date = start_date
        self.end_date = end_date
        self.verbose = verbose

        self.event_queue = queue.Queue()

        self.data_handler.events = self.event_queue
        self.strategy.events = self.event_queue
        self.portfolio.events = self.event_queue
        self.execution_handler.events = self.event_queue

        self.events_processed = 0

    def run(self):
        if self.verbose == True:
            start_time = time.time()

        while True:
            if self.data_handler.continue_backtest == True:
                self.data_handler.update_data()    
            else:
                break

            while True:
                try:
                    event = self.event_queue.get(False)
                except:
                    break
                else:
                    if event is not None:

                        self.events_processed += 1

                        if event.type == "MARKET":
                            self.strategy.calculate_signal(event)
                            self.portfolio.update_market()
                        elif event.type == "SIGNAL":
                            self.portfolio.update_signal(event)
                        elif event.type == "ORDER":
                            self.execution_handler.execute_order(event)
                        elif event.type == "FILL":
                            self.portfolio.update_fill(event)

        end_time = time.time()
        if self.verbose:
            print(f"Backtest completed in {end_time-start_time}")
            print(f"{self.events_processed} Events have been processed")

    def get_results(self,show=True):
        report = self.performance_report(self.portfolio)
        report.create_equity_curve_dataframe()
        stat = report.report(show)
        return stat



                

        



        
