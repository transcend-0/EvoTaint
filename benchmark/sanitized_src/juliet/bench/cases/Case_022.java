package juliet.bench.cases;
import juliet.bench.BenchMocks;

import testcasesupport.*;

import java.io.*;
import javax.servlet.http.*;


public class Case_022 
{
    public static String data;

    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {

        
        data = request.getParameter("name");

        (new Case_022b()).sinkStep_1(request, response);
    }

    




    
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {

        
        data = "foo";

        (new Case_022b()).sinkStep_2(request, response);
    }

    




    




}
