package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;


public class Case_045 
{
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        Case_045_base baseObject = new Case_045_impl2();
        baseObject.action(data , request, response);
    }

    




    
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = "foo";

        Case_045_base baseObject = new Case_045_impl1();
        baseObject.action(data , request, response);
    }

    




    





}
