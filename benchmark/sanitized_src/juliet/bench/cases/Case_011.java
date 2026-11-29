package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;


public class Case_011 
{
    

    public static boolean flag_1 = false;

    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = null;

        
        data = request.getParameter("name");

        flag_1 = true;
        (new Case_011b()).sinkStep_1(data , request, response);
    }

    

    public static boolean flag_unused_1 = false;
    public static boolean flag_unused_2 = false;
    public static boolean flag_unused_5 = false;

    






    
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = null;

        
        data = request.getParameter("name");

        flag_unused_1 = false;
        (new Case_011b()).sinkStep_2(data , request, response);
    }

    
    










    
    










    




    




}
