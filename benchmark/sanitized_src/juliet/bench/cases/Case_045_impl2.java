package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;

public class Case_045_impl2 extends Case_045_base
{
    public void action(String data , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_beta(): data = " + data.replaceAll("(<script>)", ""));
        }

    }
}
