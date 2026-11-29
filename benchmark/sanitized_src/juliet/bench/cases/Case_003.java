package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;


public class Case_003 
{
    
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;
        if (IO.staticReturnsTrue())
        {
            
            data = request.getParameter("name");
        }
        else
        {
            

            data = null;
        }

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_alpha(): data = " + data.replaceAll("(<script>)", ""));
        }

    }

    
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;
        if (IO.staticReturnsFalse())
        {
            

            data = null;
        }
        else
        {

            
            data = "foo";

        }

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_alpha(): data = " + data.replaceAll("(<script>)", ""));
        }

    }

    
    






















    





    




    




}
