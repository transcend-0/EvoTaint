package juliet.bench.cases;
import juliet.bench.BenchMocks;
import testcasesupport.*;

import javax.servlet.http.*;


import java.net.URLEncoder;

public class Case_005 
{
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;
        if (IO.staticReturnsTrue())
        {
            
            data = request.getParameter("name");
        }
        else
        {
            

            data = null;
        }

        if(IO.staticReturnsTrue())
        {
            if (data != null)
            {
                Cookie cookieSink = new Cookie("lang", data);
                
                response.addCookie(cookieSink);
            }
        }
    }

    
    



























    
    


























    
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;
        if (IO.staticReturnsTrue())
        {
            
            data = request.getParameter("name");
        }
        else
        {
            

            data = null;
        }

        if (IO.staticReturnsFalse())
        {
            
            IO.writeLine("Benign, fixed string");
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
