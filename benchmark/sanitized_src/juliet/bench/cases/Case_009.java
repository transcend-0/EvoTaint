package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;

public class Case_009 
{
    

    public static boolean flag_2 = false;

    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        flag_2 = true;
        data = (new Case_009b()).sourceStep_2(request, response);

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_beta(): data = " + data.replaceAll("(<script>)", ""));
        }

    }

    

    public static boolean flag_unused_3 = false;
    public static boolean flag_unused_4 = false;

    





    
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        flag_unused_3 = false;
        data = (new Case_009b()).sourceStep_1(request, response);

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_beta(): data = " + data.replaceAll("(<script>)", ""));
        }

    }

    
    














    




    





}
