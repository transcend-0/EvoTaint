package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;
import java.util.HashMap;

import javax.servlet.http.*;

import java.net.URLEncoder;

public class Case_035b
{
    public void sinkStep_2(HashMap<Integer,String> dataHashMap , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = dataHashMap.get(2);

        if (data != null)
        {
            Cookie cookieSink = new Cookie("lang", data);
            
            response.addCookie(cookieSink);
        }

    }

    
    












    
    public void sinkStep_1(HashMap<Integer,String> dataHashMap , HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data = dataHashMap.get(2);

        if (data != null)
        {
            Cookie cookieSink = new Cookie("lang", URLEncoder.encode(data, "UTF-8"));
            
            response.addCookie(cookieSink);
        }

    }
}
