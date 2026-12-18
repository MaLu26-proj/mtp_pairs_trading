class Market:
    '''
    '''
    def __init__(self, name):
        self.name =name
        self.assets = {}

    def get_info(self):
        pass
 
    def add_asset(self,asset):
        self.assets[asset.ticker] = asset
    
    def remove_asset(self, asset):
        del self.assets[asset.ticker]

    def get_asset(self,ticker):
        return self.assets[ticker]
    
    def list_assets(self):
        return list(self.assets.keys())

    def combine_index(self):
        comb_index = self.assets[self.list_assets()[0]].data.index
        for element in self.assets:
            comb_index= comb_index.union(self.assets[element].data.index)

        for element in self.assets:
            stock_object = self.assets[element]
            if comb_index.difference(stock_object.data.index).empty is False:
                print(f"To {stock_object.ticker} has been added {comb_index.difference(stock_object.data.index).tolist()}")
                stock_object.data = stock_object.data.reindex(index= comb_index, method='ffill')
            
