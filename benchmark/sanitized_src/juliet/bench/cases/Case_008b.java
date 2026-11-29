package juliet.bench.cases;
import juliet.bench.BenchMocks;

import testcasesupport.*;

import javax.servlet.http.*;


public class Case_008b
{
    public String sourceStep_2(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        if (Case_008.flag_2)
        {
            
            data = request.getParameter("name");
        }
        else
        {
            

            data = null;
        }
        return data;
    }

    
    public String sourceStep_1(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        if (Case_008.flag_unused_3)
        {
            

            data = null;
        }
        else
        {

            
            data = "foo";

        }

        return data;
    }

    
    

















}
