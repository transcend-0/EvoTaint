package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;

import java.net.URLEncoder;

public class Case_011b
{
    public void sinkStep_1(String data , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        if (Case_011.flag_1)
        {
            if (data != null)
            {
                Cookie cookieSink = new Cookie("lang", data);
                
                response.addCookie(cookieSink);
            }
        }
        else
        {
            

            data = null;
        }
    }

    
    public void sinkStep_2(String data , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        if (Case_011.flag_unused_1)
        {
            

            data = null;
        }
        else
        {

            if (data != null)
            {
                Cookie cookieSink = new Cookie("lang", URLEncoder.encode(data, "UTF-8"));
                
                response.addCookie(cookieSink);
            }

        }
    }

    
    


















    
    

















}
