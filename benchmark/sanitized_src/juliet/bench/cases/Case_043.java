package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;


public class Case_043 
{
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        Case_043_base baseObject = new Case_043_impl2();
        baseObject.action(data , request, response);
    }

    





    
    










    
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        Case_043_base baseObject = new Case_043_impl1();
        baseObject.action(data , request, response);
    }

    




    




}
