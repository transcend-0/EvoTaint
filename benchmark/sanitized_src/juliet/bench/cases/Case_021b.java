package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;

public class Case_021b
{
    public void sinkStep_1(Case_021.Container dataContainer , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = dataContainer.containerOne;

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_alpha(): data = " + data.replaceAll("(<script>)", ""));
        }

    }

    
    public void sinkStep_2(Case_021.Container dataContainer , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = dataContainer.containerOne;

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_alpha(): data = " + data.replaceAll("(<script>)", ""));
        }

    }
}
