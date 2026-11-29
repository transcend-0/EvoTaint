package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;
import java.util.HashMap;

import javax.servlet.http.*;

public class Case_033b
{
    public void sinkStep_2(HashMap<Integer,String> dataHashMap , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = dataHashMap.get(2);

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_beta(): data = " + data.replaceAll("(<script>)", ""));
        }

    }

    
    public void sinkStep_1(HashMap<Integer,String> dataHashMap , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = dataHashMap.get(2);

        if (data != null)
        {
            
            response.getWriter().println("<br>entry_beta(): data = " + data.replaceAll("(<script>)", ""));
        }

    }
}
