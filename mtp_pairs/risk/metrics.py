#script that containse some risk metrics
import pandas as pd 
import numpy as np 
from scipy import stats
import matplotlib.pyplot as plt

##### annual return #####

def get_annual_returns(data):
    years = len(data)/252
    return (data.iloc[-1]/
            data.iloc[0])**(1/years)-1

##### VaR #####
"""
computes historical and parametric Var/Expected Shortfall. parametric
VaR and Expected Shortfall assume normal returns
Parameters:
returns - pd Series or DataFrame, should be log returns
alpha - float
"""
def get_historical_var(returns, alpha):
    return returns.quantile(alpha)

def get_historical_es(returns, alpha):
    var = get_historical_var(returns, alpha)
    es = returns[returns<=var].mean()
    return es

def get_parametric_var(returns, alpha):
    mean = returns.mean()
    std = returns.std()
    var = mean + std*stats.norm.ppf(alpha)
    return var

def get_parametric_es(returns, alpha):
    mean = returns.mean()
    std = returns.std()
    ppf_alpha = stats.norm.ppf(alpha)
    es = -mean + std*stats.norm.pdf(ppf_alpha, loc=0, scale=1)/alpha
    return es

##### Drawdown #####
"""
calculate some Drawdown related metrics
Parameters:
equity_curve - pandas Series/Dataframe with DatetimeIndex
"""
def get_drawdown(equity_curve):
    rolling_max = equity_curve.cummax()
    dd = (equity_curve-rolling_max)/rolling_max
    return dd

def get_max_drawdown(equity_curve):
    return get_drawdown(equity_curve).min()

def get_duration_drawdown(equity_curve):
    """
    Output:
    Tuple of max Duration of DrawDown und Mean duration of drawdown
    """
    dd = get_drawdown(equity_curve)
    dd_start = dd[(dd==0) & (dd.shift(-1).fillna(dd.iloc[-1])<0)].index.tolist()
    dd_end = dd[(dd==0) & (dd.shift(1).fillna(0)<0 )].index.tolist()
    if len(dd_start) != len(dd_end):
        dd_end.append(dd.index[-1])

    idx_start = pd.DatetimeIndex(dd_start)
    idx_end = pd.DatetimeIndex(dd_end)
    dd_duration = idx_end-idx_start

    return (dd_duration.max(), dd_duration.mean())

def plot_drawdown_equity(equity_curve):
    dd = get_drawdown(equity_curve)
    rolling_max = equity_curve.cummax()
    fig,axes = plt.subplots(2,1, figsize=(12,5))

    axes[0].plot(equity_curve.index, equity_curve, color="navy", label="Equity")
    axes[0].plot(rolling_max.index, rolling_max, color="red", label="Cummulativ Maximum")
    axes[0].fill_between(equity_curve.index, y1= equity_curve, y2=rolling_max, color="red", alpha=0.3, interpolate=True)
    axes[0].set_title("Equity Curve over time")
    axes[0].set_ylabel("Equity")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    axes[1].plot(dd.index, dd, color="red", label="Drawdown")
    axes[1].fill_between(dd.index,dd,color="red",alpha=0.3)
    axes[1].set_title("Drawdown over time")
    axes[1].set_ylabel("Drawdown")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    plt.tight_layout()
    plt.show()


##### Risk-Return ration#####
"""
calculate some Drawdown related metrics
Parameters:
equity_curve - pandas Series/Dataframe with DatetimeIndex
returns - pandas Series/Dataframe with DatetimeIndex
"""
def get_calmar_ratio(equity_curve,risk_free): #risk_free annulized
    carg= (equity_curve.iloc[-1]/equity_curve.iloc[0])**(252/(len(equity_curve)-1))-1
    mdd = get_max_drawdown(equity_curve)
    return (carg-risk_free)/abs(mdd)

def get_sharpe_ration(returns,risk_free):#risk_free dailiy
    sharp = (returns.mean()-risk_free)/(returns-risk_free).std() * np.sqrt(252)
    return sharp

def get_sortino_ratio(returns, risk_free):#risk_free daily
    df= returns.sub(risk_free)
    df[df>0] = 0
    df = df**2
    downside_deviation = np.sqrt(df.mean())
    return returns.sub(risk_free).mean()/downside_deviation * np.sqrt(252)
