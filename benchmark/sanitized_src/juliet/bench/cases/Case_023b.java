package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;

import java.net.URLEncoder;

public class Case_023b
{
    public void sinkStep_2(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = Case_023.data;

        if (data != null)
        {
            Cookie cookieSink = new Cookie("lang", data);
            
            response.addCookie(cookieSink);
        }

    }

    
    public void sinkStep_1(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = Case_023.data;

        if (data != null)
        {
            Cookie cookieSink = new Cookie("lang", data);
            
            response.addCookie(cookieSink);
        }

    }

    
    











}
