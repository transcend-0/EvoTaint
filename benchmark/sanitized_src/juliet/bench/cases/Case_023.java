package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;


public class Case_023 
{
    public static String data;

    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {

        
        data = request.getParameter("name");

        (new Case_023b()).sinkStep_2(request, response);
    }

    





    
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {

        
        data = "foo";

        (new Case_023b()).sinkStep_1(request, response);
    }

    
    








    




    




}
