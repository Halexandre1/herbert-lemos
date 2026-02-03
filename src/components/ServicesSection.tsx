import { motion } from "framer-motion";
import { useInView } from "framer-motion";
import { useRef } from "react";
import { Building2, Calculator, Receipt, TrendingUp } from "lucide-react";

const ServicesSection = () => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });

  const services = [
    {
      icon: Building2,
      title: "Abertura de Empresas",
      description:
        "Constituição empresarial completa com escolha do melhor regime tributário para seu negócio.",
    },
    {
      icon: Calculator,
      title: "Gestão Fiscal",
      description:
        "Apuração de impostos, obrigações acessórias e planejamento tributário estratégico.",
    },
    {
      icon: Receipt,
      title: "Imposto de Renda",
      description:
        "Declaração completa para pessoa física e jurídica com máximo aproveitamento legal.",
    },
    {
      icon: TrendingUp,
      title: "Consultoria Financeira",
      description:
        "Análise e orientação para tomada de decisões estratégicas no seu negócio.",
    },
  ];

  return (
    <section id="servicos" className="section-padding" ref={ref}>
      <div className="container-custom">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={isInView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.6 }}
          className="text-center mb-16"
        >
          <span className="inline-block px-4 py-2 bg-accent/10 text-accent rounded-full text-sm font-medium mb-4">
            Nossos Serviços
          </span>
          <h2 className="heading-section text-primary mb-4">
            Soluções Completas para Sua Empresa
          </h2>
          <p className="text-body max-w-2xl mx-auto">
            Da abertura da empresa ao planejamento financeiro, cuidamos de tudo para você crescer com tranquilidade
          </p>
        </motion.div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {services.map((service, index) => (
            <motion.div
              key={service.title}
              initial={{ opacity: 0, y: 30 }}
              animate={isInView ? { opacity: 1, y: 0 } : {}}
              transition={{ duration: 0.6, delay: index * 0.1 }}
              className="group relative bg-card rounded-xl p-6 transition-all duration-300 hover:-translate-y-2 overflow-hidden cursor-pointer"
              style={{ boxShadow: "var(--shadow-card)" }}
            >
              {/* Hover overlay */}
              <div className="absolute inset-0 bg-primary opacity-0 group-hover:opacity-100 transition-opacity duration-300 rounded-xl" />

              {/* Content */}
              <div className="relative z-10">
                <div className="w-12 h-12 bg-accent/10 rounded-lg flex items-center justify-center mb-5 group-hover:bg-accent/20 transition-colors duration-300">
                  <service.icon className="w-6 h-6 text-accent group-hover:text-accent-foreground transition-colors duration-300" />
                </div>
                <h3 className="text-lg font-semibold text-primary group-hover:text-primary-foreground mb-3 transition-colors duration-300">
                  {service.title}
                </h3>
                <p className="text-sm text-muted-foreground group-hover:text-primary-foreground/80 leading-relaxed transition-colors duration-300">
                  {service.description}
                </p>
              </div>

              {/* Arrow indicator on hover */}
              <div className="absolute bottom-6 right-6 opacity-0 group-hover:opacity-100 transition-all duration-300 transform translate-y-2 group-hover:translate-y-0">
                <svg
                  className="w-5 h-5 text-accent-foreground"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M17 8l4 4m0 0l-4 4m4-4H3"
                  />
                </svg>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
};

export default ServicesSection;
