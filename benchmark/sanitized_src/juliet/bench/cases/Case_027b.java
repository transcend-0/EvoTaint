package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;

public class Case_027b
{
    public void sinkStep_2(String dataArray[] , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = dataArray[2];

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_beta(): data = " + data.replaceAll("(<script>)", ""));
        }

    }

    
    public void sinkStep_1(String dataArray[] , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = dataArray[2];

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_beta(): data = " + data.replaceAll("(<script>)", ""));
        }

    }
}
