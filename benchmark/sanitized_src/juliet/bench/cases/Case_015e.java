package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;

public class Case_015e
{
    public void sinkStep_1(String data , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_alpha(): data = " + data.replaceAll("(<script>)", ""));
        }

    }

    
    public void sinkStep_2(String data , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_alpha(): data = " + data.replaceAll("(<script>)", ""));
        }

    }
}
