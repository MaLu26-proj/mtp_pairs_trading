import pandas as pd 
from abc import ABC, abstractmethod
from . import metrics as rs

class Performance(ABC):
    """
    creates performance reports and monitoring
    """
    @abstractmethod
    def report(self):
        """
        returns performance report
        """
        raise NotImplementedError

class SimplePerformanceReport(Performance):
    """
    returns basic performace statistics and plots
    """
    def __init__(self,portfolio):
        """
        Parameters:
        portfolio - Portfolio Manager containing the portfolio data
        """
        self.portfolio = portfolio
        self.summary = pd.DataFrame()
        self.trade_info = pd.DataFrame()

    def create_equity_curve_dataframe(self):
        """
        creates equity curve
        """
        summary = pd.DataFrame(self.portfolio.all_holdings).set_index("time")
        summary["returns"] = summary["total"].pct_change().fillna(0)
        summary["equity"] = (1+summary["returns"]).cumprod()
        self.summary = summary

    def report(self,show=True):
        """
        performance statistics for equity curve
        """

        alpha = 0.05

        cagr = rs.get_annual_returns(self.summary["equity"])
        hist_VaR = rs.get_historical_var(self.summary["returns"], alpha)
        hist_ES = rs.get_historical_es(self.summary["returns"], alpha)
        max_drawdown = rs.get_max_drawdown(self.summary["equity"])
        max_drawdown_duration,mean_drawdown_duration = rs.get_duration_drawdown(self.summary["equity"])
        sharpe_ratio = rs.get_sharpe_ration(self.summary["returns"],0)
        calmar_ratio = rs.get_calmar_ratio(self.summary["equity"],0)
        sortino_ratio = rs.get_sortino_ratio(self.summary["returns"],0)

        if show is True:
            print(f"CAGR: {cagr}")
            print(f"Sharpe Ratio: {sharpe_ratio}")
            print(f"Sortino Ratio: {sortino_ratio}")
            print(f"Calmar Ratio: {calmar_ratio}")
            print(f"Maximum Drawdown: {max_drawdown}")
            print(f"Maximum Drawdown Duartion: {max_drawdown_duration}")
            print(f"Mean Drawdown Duration: {mean_drawdown_duration}")
            print(f"Historical Value at Risk ({alpha*100}%): {hist_VaR*100}%")
            print(f"Historical Expected Shorfall ({alpha*100}%): {hist_ES*100}%")

            rs.plot_drawdown_equity(self.summary["equity"])

        return cagr,hist_VaR,max_drawdown,sharpe_ratio,calmar_ratio







        