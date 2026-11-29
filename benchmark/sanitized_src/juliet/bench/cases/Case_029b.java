package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;

import java.net.URLEncoder;

public class Case_029b
{
    public void sinkStep_2(String dataArray[] , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = dataArray[2];

        if (data != null)
        {
            Cookie cookieSink = new Cookie("lang", data);
            
            response.addCookie(cookieSink);
        }

    }

    
    












    
    public void sinkStep_1(String dataArray[] , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = dataArray[2];

        if (data != null)
        {
            Cookie cookieSink = new Cookie("lang", URLEncoder.encode(data, "UTF-8"));
            
            response.addCookie(cookieSink);
        }

    }
}
