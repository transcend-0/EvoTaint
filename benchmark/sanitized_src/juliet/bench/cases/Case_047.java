package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;


public class Case_047 
{
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        Case_047_base baseObject = new Case_047_impl2();
        baseObject.action(data , request, response);
    }

    





    
    










    
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        Case_047_base baseObject = new Case_047_impl1();
        baseObject.action(data , request, response);
    }

    




    




}
