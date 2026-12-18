import pandas as pd
import numpy as np 


class MTP():
    """
    Calculation of the maximal Minimum-Total-Profit(MTP) trade entry by solving the Nystrom Approximation for the Trade and Inter-Trade duration (TD/ITD).
    
    Cointegration error/AR(1) process is assumed to have mean 0. (allow intercept in regression!)
    
    Args:
        ar_var (float): the variance of the innovations of the AR(1)-Process
        spread_var (float): the varaince of the AR(1)-Process
        ar_coef (float): the Parameter phi of the AR(1) process
    """
    def __init__(self, ar_var, ar_coef):
        self.ar_var = ar_var
        self.spread_var = ar_var/(1-ar_coef**2)
        self.ar_coef = ar_coef

    def grid(self, lo, hi, steps):
        """ returns the grid, weights and stepzize for the Nystrom Method and Integral discretization via trapezoid rule"""
        h = (hi-lo)/steps
        w = 2*np.ones(steps+1)
        w[[0,-1]] = 1
        return np.linspace(lo, hi, steps+1), w, h

    def kernel(self, grid_x, grid_y):
        """returns the kernel matrix on given (x,y)-grid"""
        X,Y = np.meshgrid(grid_x, grid_y, indexing='ij')
        K = 1/(np.sqrt(2*np.pi*self.ar_var))*np.exp(-((Y-self.ar_coef*X)**2)/(2*self.ar_var))
        return K

    def nystrom_solver(self,lo,hi,steps,source_term):
        """
        Calculates the Nystrom Method of the Fredholm Equation of the Second Kind w.r.t the source_term. The grid is given by hi, lo and steps. 
        
        Args:
            lo (float): lower end of the grid on which the method is performed
            hi (float): Upper end of the grid on which the method is performed
            steps (int): number of steps pn the grid
            source_term (Numpy Array): values of the source function on the grid
        
        Returns: 
            tuple: Solver of Nystrom Method,grid,weights,stepsize
        """
        grid,w,h = self.grid(lo,hi,steps)
        K =self.kernel(grid,grid)
        Id = np.eye(steps+1)
        return np.linalg.solve(Id-K*h/2*w,source_term),grid,w,h

    def nystrom_approximation(self,lo,hi,steps,K=None,source_term_1=None,source_term_2=1):
        """
        Calculates the Nystrom-Approximation function after solving the Fredholm-Equation of the Second Kind on the same grid
        
        Args:
            lo (float): lower end of the grid on which the method is performed
            hi (float): Upper end of the grid on which the method is performed
            steps (int): number of steps pn the grid
            K (2-D Numpy Array): Kernel Matrix for calculating the Nystrom-Method/Approximation
            source_term_1 (1-D Numpy Array): values of the source function on the grid for Nystrom-Method
            source_term_2 (1-D Numpy Array): values of second source function on the grid for Nystrom-Approximation

        Returns: Nystrom-Approximation Function
        """
        if source_term_1 is None:
            source_term_1 = np.ones(steps+1)
        if K is None:
            K = self.kernel
        u,grid,w,h = self.nystrom_solver(lo,hi,steps,source_term_1)
        def approx(x):
            K_x = K([x],grid)*w*h/2
            return source_term_2+np.dot(K_x,u).item()
        return approx


    def solve_durations(self, hi, steps):
        """
        Calculates the Trade-Duration TD and the Inter-Trade-Duration ITD by using the Nytrom-Method and the Nystrom-Approximation via trapezoid rule.
        Both, the Nytrom-Method and the Nystrom-Approximation, are performed on the same grid.

        Args:
            hi (float>0): Upper end/upper limit of gird/integration in the Nystrom Method/Approximation
            steps (int): Number of equidistant points on the grid

        Returns:
            tuple: TD and ITD as 1D arrays 
            """
            
        TD,grid,_,_ = self.nystrom_solver(0,hi,steps,np.ones(steps+1))
        ITD = np.zeros(steps+1)
        for idx,value in enumerate(grid):
            ITD[idx] = self.nystrom_approximation(-hi,value,steps,self.kernel,np.ones(steps+1),1)(0)

        return TD,ITD

    def get_mtp(self,hi, steps, ti=252):
        """
        calculates the MTP-Entry as the ArgMax of the expected Trade-Profit per time
        
        Args:
        hi (float>0): Upper end/upper limit of gird/integration in the Nystrom Method/Approximation 
        steps (int): Number of equidistant points on the grid
        ti (int>0): Time-Unit
        
        Returns:
        tuple: MTP-Vector on the gird, optimal Entry
        """
        grid = self.grid(0,hi,steps)[0]
        TD,ITD = self.solve_durations(hi,steps)

        MTP = (ti/(TD+ITD)-1)*grid
        entry = grid[np.argmax(MTP)]

        return MTP,entry

    #Nystrom-Method and Approximation for solving the Derivarive Equations obtained by differenciating w.r.t. sigma and phi. Not used in Tests.

    def kernel_phi(self,grid_x,grid_y):
        K = self.kernel(grid_x,grid_y)
        sigma = np.sqrt(self.ar_var)
        X,Y = np.meshgrid(grid_x,grid_y,indexing='ij')
        return K*sigma**(-2)*X*(Y-self.ar_coef*X)

    def kernel_sigma(self,grid_x,grid_y):
        K = self.kernel(grid_x,grid_y)
        sigma = np.sqrt(self.ar_var)
        X,Y = np.meshgrid(grid_x,grid_y,indexing='ij')
        return ((Y-self.ar_coef*X)**2)*sigma**(-3)*K-sigma**(-1)*K
    

    def solve_derivative_durations(self,hi,steps):

        u,grid,w,h = self.nystrom_solver(0,hi,steps,np.ones(steps+1))
       
        K_phi = h/2*w*self.kernel_phi(grid,grid)
        K_sigma = h/2*w*self.kernel_sigma(grid,grid)
        
        g_sigma = np.dot(K_sigma,u)
        g_phi =  np.dot(K_phi,u)

        DTD_sigma = self.nystrom_solver(0,hi,steps,g_sigma)[0]
        DTD_phi = self.nystrom_solver(0,hi,steps,g_phi)[0]

        DITD_sigma = np.zeros(steps+1)
        for idx,value in enumerate(grid):
            u_a,grid_a,w_a,h_a = self.nystrom_solver(-hi,value,steps,np.ones(steps+1))
            g = np.dot(w_a*h_a/2*self.kernel_sigma(grid_a,grid_a),u_a)
            g_0 = np.dot(w_a*h_a/2*self.kernel_sigma([0],grid_a),u_a).item()
            DITD_sigma[idx] = self.nystrom_approximation(-hi,value,steps,self.kernel,g,g_0)(0)

        DITD_phi = np.zeros(steps+1)
        for idx,value in enumerate(grid):
            u_a,grid_a,w_a,h_a = self.nystrom_solver(-hi,value,steps,np.ones(steps+1))
            g = np.dot(w_a*h_a/2*self.kernel_phi(grid_a,grid_a),u_a)
            g_0 = np.dot(w_a*h_a/2*self.kernel_phi([0],grid_a),u_a).item()
            DITD_phi[idx] = self.nystrom_approximation(-hi,value,steps,self.kernel,g,g_0)(0)

        return DTD_sigma,DITD_sigma,DTD_phi,DITD_phi

    def get_mtp_deriv(self,hi,steps,ti=252):
        grid = self.grid(0,hi,steps)[0]
        TD,ITD = self.solve_durations(hi,steps)
        DTD_sigma,DITD_sigma,DTD_phi,DITD_phi = self.solve_derivative_durations(hi,steps)

        DMTP_sigma = -(ti*grid)*(DTD_sigma+DITD_sigma)/(TD+ITD)**(2)
        DMTP_phi = -(ti*grid)*(DTD_phi+DITD_phi)/(TD+ITD)**(2)

        return DMTP_sigma,DMTP_phi










    
         

         


    




           




    
        


        

    

